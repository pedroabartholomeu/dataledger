import uuid

from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.vendors.models import VendorProcessor
from backend.modules.vendors.rules import EEA_COUNTRY_CODES
from backend.modules.vendors.tia import (
    ADEQUACY_COUNTRY_CODES,
    TIAAssessmentInput,
    TIAAssessmentResult,
    TIAOutcome,
    TIARuleId,
)

TIA_RULES_VERSION = "1.0.0"


def evaluate_vendor_tia(
    vendor: VendorProcessor,
    rat_activities: list[TreatmentActivity],
    tia_input: TIAAssessmentInput,
    tia_id: str | None = None,
) -> TIAAssessmentResult:
    """Evalúa de forma determinista el impacto de transferencias internacionales (Schrems II / CEPD 01/2020)."""
    all_countries = {
        code.strip().upper()
        for code in [
            vendor.country,
            *vendor.processing_locations,
            *(sub.country for sub in vendor.subprocessors),
        ]
        if code and code.strip()
    }
    non_eea_countries = sorted(code for code in all_countries if code not in EEA_COUNTRY_CODES)

    adequate_countries = [
        code
        for code in non_eea_countries
        if code in ADEQUACY_COUNTRY_CODES or (code == "US" and tia_input.eu_us_dpf_certified)
    ]
    non_adequate_countries = [code for code in non_eea_countries if code not in adequate_countries]

    rat_by_id = {act.id: act for act in rat_activities}
    sensitive_rat_ids = sorted(
        rid
        for rid in set(vendor.linked_rat_ids)
        if rid in rat_by_id
        and (rat_by_id[rid].has_special_categories or rat_by_id[rid].involves_minors)
    )

    tech = tia_input.supplementary_technical_measures
    contract = tia_input.supplementary_contractual_measures
    has_strong_technical = tech.e2e_encryption_eu_keys or tech.pseudonymization_pre_transfer
    has_any_technical = has_strong_technical or tech.split_processing
    has_contractual = (
        contract.transparency_report_commitment
        or contract.challenge_unlawful_requests
        or contract.notify_subject_if_permitted
    )

    mechanism = tia_input.transfer_mechanism
    requires_strong_technical = (
        tia_input.government_access_risk == "high" or bool(sensitive_rat_ids)
    )

    outcome: TIAOutcome
    triggered_rules: list[TIARuleId]
    explanation: str

    unmapped_international = vendor.international_transfer and not non_eea_countries

    if not non_adequate_countries and (
        not unmapped_international or mechanism == "adequacy_art_45"
    ):
        outcome = "transfer_allowed_adequate"
        triggered_rules = ["R-TIA-01"]
        if not non_eea_countries:
            explanation = (
                "Tratamiento localizado exclusivamente en el EEE "
                "o amparado por decisión de adecuación Art. 45 RGPD."
            )
        else:
            explanation = (
                f"Todos los países fuera del EEE ({', '.join(adequate_countries)}) "
                "disponen de decisión de adecuación UE vigente o certificación EU-US DPF."
            )
    elif mechanism in {"none", "adequacy_art_45", "eu_us_dpf"}:
        outcome = "transfer_blocked_unmitigated"
        triggered_rules = ["R-TIA-02"]
        dest = ", ".join(non_adequate_countries) if non_adequate_countries else "tercer país no especificado"
        if mechanism == "none":
            explanation = (
                f"Transferencia hacia {dest} sin mecanismo válido del Capítulo V RGPD."
            )
        elif mechanism == "eu_us_dpf":
            explanation = (
                f"Se invoca EU-US DPF para {dest}, pero no consta certificación vigente "
                "para todos los destinos fuera del EEE."
            )
        else:
            explanation = (
                f"Se invoca adecuación Art. 45 RGPD, pero {dest} carece de decisión de adecuación vigente."
            )
    elif mechanism in {"scc_art_46", "bcr_art_47"}:
        tech_ok = has_strong_technical if requires_strong_technical else has_any_technical
        if tech_ok and has_contractual:
            outcome = "transfer_allowed_with_measures"
            triggered_rules = ["R-TIA-04"]
            explanation = (
                f"Transferencia hacia {', '.join(non_adequate_countries) or 'tercer país'} "
                f"respaldada por {mechanism} con medidas técnicas y contractuales suplementarias "
                "alineadas con las Recomendaciones CEPD 01/2020."
            )
        else:
            outcome = "transfer_high_risk_action_required"
            triggered_rules = ["R-TIA-03"]
            gaps: list[str] = []
            if requires_strong_technical and not has_strong_technical:
                reasons = []
                if tia_input.government_access_risk == "high":
                    reasons.append("riesgo alto de acceso gubernamental")
                if sensitive_rat_ids:
                    reasons.append(f"datos Art. 9/menores ({', '.join(sensitive_rat_ids)})")
                gaps.append(
                    f"falta medida técnica fuerte (cifrado E2E con claves UE o seudonimización previa) por {' y '.join(reasons)}"
                )
            elif not has_any_technical:
                gaps.append("falta al menos una medida técnica suplementaria CEPD 01/2020")
            if not has_contractual:
                gaps.append("falta al menos una medida contractual suplementaria")
            explanation = (
                f"Transferencia hacia {', '.join(non_adequate_countries) or 'tercer país'} "
                f"con {mechanism} requiere mitigación adicional: {'; '.join(gaps)}."
            )
    else:
        # derogation_art_49: excepción puntual que siempre exige valoración expresa del DPO
        outcome = "transfer_high_risk_action_required"
        triggered_rules = ["R-TIA-03"]
        explanation = (
            f"La transferencia hacia {', '.join(non_adequate_countries) or 'tercer país'} "
            "invoca una excepción del Art. 49 RGPD, de interpretación restrictiva y sujeta a validación motivada del DPO."
        )

    return TIAAssessmentResult(
        tia_id=tia_id or f"TIA-{vendor.id}-{uuid.uuid4().hex[:8].upper()}",
        vendor_id=vendor.id,
        rules_version=TIA_RULES_VERSION,
        input_snapshot=tia_input,
        non_eea_countries=non_eea_countries,
        adequate_countries=adequate_countries,
        non_adequate_countries=non_adequate_countries,
        inherited_sensitive_rat_ids=sensitive_rat_ids,
        outcome=outcome,
        triggered_rules=triggered_rules,
        explanation=explanation,
        requires_human_review=True,
    )
