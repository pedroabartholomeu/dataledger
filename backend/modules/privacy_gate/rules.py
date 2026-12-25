from backend.modules.privacy_gate.models import (
    GateObligationCode,
    GateObligationItem,
    GateVerdict,
    PrivacyGateInput,
)
from backend.modules.vendors.rules import EEA_COUNTRY_CODES

PRIVACY_GATE_RULES_VERSION = "1.0.0"

LEGAL_BASIS_LABELS = {
    "contract": "Art. 6.1.b RGPD — Ejecución de contrato",
    "legal_obligation": "Art. 6.1.c RGPD — Obligación legal",
    "consent": "Art. 6.1.a RGPD — Consentimiento explícito",
    "legitimate_interest": "Art. 6.1.f RGPD — Interés legítimo",
    "public_interest": "Art. 6.1.e RGPD — Misión de interés público",
}


def evaluate_privacy_gate(
    data: PrivacyGateInput,
) -> tuple[GateVerdict, list[GateObligationItem], list[str]]:
    """Evalúa de forma 100% determinista las obligaciones Art. 25 RGPD."""
    if not data.processes_personal_data:
        return "fast_track_low_risk", [], ["R-PG-01"]

    obligations: dict[GateObligationCode, GateObligationItem] = {}
    triggered: list[str] = []

    # R-PG-02: Tratamiento base de datos personales
    triggered.append("R-PG-02")
    obligations["rat_registration"] = GateObligationItem(
        code="rat_registration",
        title="Alta en el Registro de Actividades de Tratamiento (RAT)",
        legal_ref="Art. 30 RGPD / Art. 31 LOPDGDD",
        blocking=False,
        target_route="rat",
        rationale="La iniciativa trata datos personales y debe constar documentada en el RAT vivo.",
    )
    obligations["layered_notice_art11"] = GateObligationItem(
        code="layered_notice_art11",
        title="Cláusula de información por capas (1.ª y 2.ª capa)",
        legal_ref="Arts. 13-14 RGPD / Art. 11 LOPDGDD",
        blocking=False,
        target_route="rat",
        rationale="Debe facilitarse información transparente al interesado antes o durante la recogida.",
    )
    obligations["toms_art32_review"] = GateObligationItem(
        code="toms_art32_review",
        title="Revisión de medidas técnicas y organizativas (TOMs)",
        legal_ref="Art. 32 RGPD / ENS",
        blocking=False,
        target_route="rat",
        rationale="Aplicar controles proporcionales de cifrado, acceso mínimo, backups y trazabilidad.",
    )

    # R-PG-03: Proveedor externo / SaaS y transferencia internacional fuera del EEE
    if data.uses_external_vendor_or_saas:
        triggered.append("R-PG-03")
        obligations["dpa_art28"] = GateObligationItem(
            code="dpa_art28",
            title="Contrato de encargo de tratamiento (DPA)",
            legal_ref="Art. 28.3 RGPD / Art. 33 LOPDGDD",
            blocking=False,
            target_route="vendors",
            rationale="Todo proveedor SaaS o externo con acceso a datos personales exige DPA firmado.",
        )
        country = data.vendor_country_code.strip().upper()
        if country and country not in EEA_COUNTRY_CODES:
            obligations["tia_schrems_ii"] = GateObligationItem(
                code="tia_schrems_ii",
                title=f"Evaluación de Impacto de Transferencia (TIA) — destino {country}",
                legal_ref="Arts. 44-49 RGPD / CEPD 01/2020 (Schrems II)",
                blocking=True,
                target_route="vendors",
                rationale=(
                    f"El país del proveedor ({country}) está fuera del Espacio Económico Europeo; "
                    "se requiere acreditar adecuación/DPF o medidas suplementarias antes de lanzar."
                ),
            )

    # R-PG-04: Categorías especiales, menores, perfilado o monitorización a gran escala
    if (
        data.involves_special_categories_or_minors
        or data.involves_profiling_or_large_scale_monitoring
    ):
        triggered.append("R-PG-04")
        obligations["dpia_screening_and_full"] = GateObligationItem(
            code="dpia_screening_and_full",
            title="Cribado y Evaluación de Impacto (EIPD Art. 35)",
            legal_ref="Art. 35 RGPD / Criterios CEPD WP248",
            blocking=True,
            target_route="rat",
            rationale=(
                "Datos Art. 9, menores, perfilado o monitorización sistemática disparan la "
                "obligación de documentar EIPD antes de la puesta en producción."
            ),
        )

    # R-PG-05: Interés legítimo -> LIA obligatoria
    if data.legal_basis_candidate == "legitimate_interest":
        triggered.append("R-PG-05")
        obligations["lia_art6_1_f"] = GateObligationItem(
            code="lia_art6_1_f",
            title="Test de ponderación de interés legítimo (LIA)",
            legal_ref="Art. 6.1.f RGPD",
            blocking=True,
            target_route="rat",
            rationale="Para basarse en interés legítimo se exige acreditar idoneidad, necesidad y proporcionalidad.",
        )

    # R-PG-06: IA o decisiones automatizadas -> EU AI Act + EIPD
    if data.uses_ai_or_automated_decisions:
        triggered.append("R-PG-06")
        obligations["ai_act_classification"] = GateObligationItem(
            code="ai_act_classification",
            title="Clasificación de riesgo EU AI Act y evaluación FRIA si aplica",
            legal_ref="Reglamento UE de IA (Arts. 5, 6, 27, 50) / Art. 22 RGPD",
            blocking=True,
            target_route="rat",
            rationale="Los sistemas de IA o decisiones automatizadas deben clasificarse antes del lanzamiento.",
        )
        if "dpia_screening_and_full" not in obligations:
            obligations["dpia_screening_and_full"] = GateObligationItem(
                code="dpia_screening_and_full",
                title="Cribado y Evaluación de Impacto (EIPD Art. 35)",
                legal_ref="Art. 35 RGPD / Criterios CEPD WP248",
                blocking=True,
                target_route="rat",
                rationale="El uso de IA o decisiones automatizadas exige completar cribado EIPD previo.",
            )

    # R-PG-07: Retención prolongada y/o servicio operativo crítico (NIS2 / ENS)
    if data.long_term_data_retention or data.handles_critical_operational_service:
        triggered.append("R-PG-07")
    if data.long_term_data_retention:
        obligations["retention_art32_schedule"] = GateObligationItem(
            code="retention_art32_schedule",
            title="Calendario de conservación y bloqueo (Art. 32 LOPDGDD)",
            legal_ref="Art. 5.1.e RGPD / Art. 32 LOPDGDD",
            blocking=False,
            target_route="retention",
            rationale="La conservación prolongada exige definir hito de bloqueo y supresión definitiva.",
        )
    if data.handles_critical_operational_service:
        current_toms = obligations["toms_art32_review"]
        obligations["toms_art32_review"] = current_toms.model_copy(
            update={
                "blocking": True,
                "legal_ref": "Art. 32 RGPD / NIS2 Art. 21 / ENS",
                "rationale": (
                    "Servicio operativo crítico: la validación de medidas TOMs y resiliencia "
                    "es requisito bloqueante previo al lanzamiento."
                ),
            }
        )

    ordered = list(obligations.values())
    has_blocking = any(item.blocking for item in ordered)
    verdict: GateVerdict = (
        "hold_mandatory_assessments_before_launch"
        if has_blocking
        else "conditional_approval_controls_required"
    )
    return verdict, ordered, triggered
