from datetime import UTC, datetime
from typing import Any

from backend.modules.fine_estimator.models import (
    AggravatingFactors,
    FineEstimationResult,
    FineSimulationInput,
    FineStepBreakdown,
    MitigatingFactors,
)
from backend.modules.incidents.models import SecurityIncidentTicket
from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.vendors.models import VendorProcessor

EDPB_FINE_RULES_VERSION = "1.0.0"

EDPB_LEGAL_CAPS = {
    "art_83_4": (10_000_000.0, 0.02),
    "art_83_5": (20_000_000.0, 0.04),
}

SERIOUSNESS_BANDS = {
    "low": (0.0, 0.05, 0.10, "Baja (0–10 % del máximo legal)"),
    "medium": (0.10, 0.15, 0.20, "Media (10–20 % del máximo legal)"),
    "high": (0.20, 0.50, 1.00, "Alta (20–100 % del máximo legal)"),
}

# Tabla oficial de ajuste por tamaño de empresa — Directrices CEPD 04/2022
TURNOVER_BRACKETS: list[tuple[float, str, float, float]] = [
    (2_000_000.0, "≤ 2 M€", 0.002, 0.004),
    (10_000_000.0, "2–10 M€", 0.004, 0.02),
    (50_000_000.0, "10–50 M€", 0.02, 0.10),
    (100_000_000.0, "50–100 M€", 0.10, 0.20),
    (250_000_000.0, "100–250 M€", 0.20, 0.50),
    (500_000_000.0, "250–500 M€", 0.50, 1.00),
    (float("inf"), "> 500 M€", 1.00, 1.00),
]

AGGRAVATING_WEIGHTS: list[tuple[str, str, float]] = [
    ("intentional_or_gross_negligence", "Intencionalidad o negligencia grave", 0.20),
    ("previous_infringements", "Infracciones previas (reincidencia)", 0.20),
    ("delayed_or_omitted_aepd_notification", "Notificación tardía u omitida a la AEPD", 0.15),
    ("lack_of_dpa_or_invalid_transfer", "Ausencia de DPA o transferencia internacional inválida", 0.15),
    ("affects_special_categories_or_minors", "Afecta categorías especiales (Art. 9) o menores", 0.15),
    ("lack_of_cooperation", "Falta de cooperación con la autoridad de control", 0.15),
]

MITIGATING_WEIGHTS: list[tuple[str, str, float]] = [
    ("prompt_mitigation_and_containment", "Mitigación y contención inmediata del daño", -0.15),
    ("proactive_voluntary_notification", "Notificación proactiva y transparente", -0.10),
    ("certified_toms_and_encryption", "TOMs verificados y cifrado robusto", -0.15),
    ("full_cooperation_with_aepd", "Cooperación plena con la AEPD", -0.10),
    ("adherence_to_codes_or_certifications", "Adhesión a códigos de conducta o certificaciones", -0.05),
]

FINE_DISCLAIMER = (
    "Estimación orientativa y determinista basada en la metodología de 5 pasos de las "
    "Directrices 04/2022 del CEPD (Art. 83 RGPD). No constituye asesoramiento jurídico "
    "vinculante ni predetermina la cuantía que pudiera imponer la AEPD u otra autoridad."
)


def _select_turnover_bracket(turnover_eur: float) -> tuple[str, float, float]:
    for limit, label, f_min, f_max in TURNOVER_BRACKETS:
        if turnover_eur <= limit:
            return label, f_min, f_max
    return TURNOVER_BRACKETS[-1][1], TURNOVER_BRACKETS[-1][2], TURNOVER_BRACKETS[-1][3]


def evaluate_edpb_fine(
    data: FineSimulationInput,
    *,
    estimation_id: str | None = None,
) -> FineEstimationResult:
    """Calcula de forma determinista la exposición sancionadora RGPD (CEPD 04/2022)."""
    fixed_cap, pct_cap = EDPB_LEGAL_CAPS[data.infringement_tier]
    turnover_cap = round(data.annual_turnover_eur * pct_cap, 2)
    legal_max = round(max(fixed_cap, turnover_cap), 2)

    sev_min, sev_mid, sev_max, sev_label = SERIOUSNESS_BANDS[data.seriousness_level]
    bracket_label, br_min, br_max = _select_turnover_bracket(data.annual_turnover_eur)
    br_mid = (br_min + br_max) / 2.0

    # Paso 2: banda de gravedad sobre el máximo legal
    band_min = round(legal_max * sev_min, 2)
    band_mid = round(legal_max * sev_mid, 2)
    band_max = round(legal_max * sev_max, 2)

    # Paso 3: importe de partida ajustado por volumen de negocio (7 tramos CEPD)
    starting_min = round(legal_max * sev_min * br_min, 2)
    starting_mid = round(legal_max * sev_mid * br_mid, 2)
    starting_max = round(legal_max * sev_max * br_max, 2)

    # Paso 4: agravantes y atenuantes Art. 83.2 con suelo 0.25x
    applied_factors: list[dict[str, Any]] = []
    sum_delta = 0.0
    for field_name, label, weight in AGGRAVATING_WEIGHTS:
        if getattr(data.aggravating, field_name):
            sum_delta += weight
            applied_factors.append(
                {
                    "code": field_name,
                    "label": label,
                    "type": "aggravating",
                    "delta_pct": round(weight * 100, 1),
                }
            )
    for field_name, label, weight in MITIGATING_WEIGHTS:
        if getattr(data.mitigating, field_name):
            sum_delta += weight
            applied_factors.append(
                {
                    "code": field_name,
                    "label": label,
                    "type": "mitigating",
                    "delta_pct": round(weight * 100, 1),
                }
            )
    multiplier = round(max(0.25, 1.0 + sum_delta), 4)

    # Paso 5: recorte estricto al techo legal máximo
    est_min = round(min(legal_max, starting_min * multiplier), 2)
    est_mid = round(min(legal_max, starting_mid * multiplier), 2)
    est_max = round(min(legal_max, starting_max * multiplier), 2)
    pct_of_cap = round((est_mid / legal_max) * 100, 2) if legal_max > 0 else 0.0

    steps = [
        FineStepBreakdown(
            step_number=1,
            rule_id="R-FINE-01",
            title="Marco legal y techo máximo (Art. 83)",
            detail=(
                f"Tramo {data.infringement_tier}: máx({fixed_cap:,.0f} €, "
                f"{pct_cap * 100:.0f}% volumen = {turnover_cap:,.0f} €)."
            ),
            min_eur=legal_max,
            mid_eur=legal_max,
            max_eur=legal_max,
        ),
        FineStepBreakdown(
            step_number=2,
            rule_id="R-FINE-02",
            title="Calificación de gravedad",
            detail=f"Nivel {sev_label} sobre el techo legal máximo.",
            min_eur=band_min,
            mid_eur=band_mid,
            max_eur=band_max,
        ),
        FineStepBreakdown(
            step_number=3,
            rule_id="R-FINE-03",
            title="Ajuste por tamaño (CEPD 04/2022)",
            detail=(
                f"Tramo {bracket_label}: factor {br_min * 100:.2f}%–{br_max * 100:.2f}% "
                "para obtener el importe de partida."
            ),
            min_eur=starting_min,
            mid_eur=starting_mid,
            max_eur=starting_max,
        ),
        FineStepBreakdown(
            step_number=4,
            rule_id="R-FINE-04",
            title="Agravantes y atenuantes (Art. 83.2)",
            detail=(
                f"{len(applied_factors)} factores aplicados; multiplicador resultante "
                f"{multiplier:.2f}x (suelo 0.25x)."
            ),
            min_eur=round(starting_min * multiplier, 2),
            mid_eur=round(starting_mid * multiplier, 2),
            max_eur=round(starting_max * multiplier, 2),
        ),
        FineStepBreakdown(
            step_number=5,
            rule_id="R-FINE-05",
            title="Exposición final acotada al techo legal",
            detail=f"Equivale al {pct_of_cap:.2f}% del techo legal máximo ({legal_max:,.0f} €).",
            min_eur=est_min,
            mid_eur=est_mid,
            max_eur=est_max,
        ),
    ]

    return FineEstimationResult(
        estimation_id=estimation_id,
        rules_version=EDPB_FINE_RULES_VERSION,
        evaluated_at_utc=datetime.now(UTC).isoformat(),
        input_snapshot=data,
        legal_cap_fixed_eur=fixed_cap,
        legal_cap_turnover_eur=turnover_cap,
        legal_max_eur=legal_max,
        turnover_bracket_label=bracket_label,
        turnover_factor_min_pct=round(br_min * 100, 2),
        turnover_factor_max_pct=round(br_max * 100, 2),
        starting_min_eur=starting_min,
        starting_mid_eur=starting_mid,
        starting_max_eur=starting_max,
        adjustment_multiplier=multiplier,
        estimated_min_eur=est_min,
        estimated_mid_eur=est_mid,
        estimated_max_eur=est_max,
        pct_of_legal_cap=pct_of_cap,
        applied_factors=applied_factors,
        step_breakdown=steps,
        triggered_rules=[s.rule_id for s in steps],
        disclaimer=FINE_DISCLAIMER,
        requires_human_review=True,
    )


def prefill_from_workspace_context(
    *,
    incident: SecurityIncidentTicket | None = None,
    activity: TreatmentActivity | None = None,
    linked_vendors: list[VendorProcessor] | None = None,
    has_strong_encryption: bool = False,
) -> dict[str, Any]:
    """Sugiere toggles iniciales del simulador a partir de hechos reales del workspace."""
    agg = AggravatingFactors()
    mit = MitigatingFactors()
    notes: list[str] = []
    suggested_name = "Escenario de exposición RGPD"
    seriousness = "medium"

    if incident is not None:
        suggested_name = f"Exposición potencial — {incident.incident_id}: {incident.title}"
        if incident.has_special_categories_art9 or incident.involves_minors:
            agg.affects_special_categories_or_minors = True
            seriousness = "high"
            notes.append(f"{incident.incident_id} afecta categorías especiales o menores.")
        if incident.containment_status in {"contained", "eradicated", "closed"}:
            mit.prompt_mitigation_and_containment = True
            notes.append(f"{incident.incident_id} consta como contenido/erradicado.")
        if has_strong_encryption:
            mit.certified_toms_and_encryption = True
            notes.append(f"{incident.incident_id} acredita cifrado robusto (Art. 34.3.a).")
        if incident.malicious_intent:
            agg.intentional_or_gross_negligence = False
            notes.append("Incidente con vector externo malicioso; revise si hubo negligencia interna.")

    if activity is not None:
        if incident is None:
            suggested_name = f"Exposición potencial — {activity.id}: {activity.name}"
        if activity.has_special_categories or activity.involves_minors:
            agg.affects_special_categories_or_minors = True
            seriousness = "high"
            notes.append(f"{activity.id} trata datos Art. 9 o menores.")
        if activity.international_transfers and not activity.transfer_mechanism:
            agg.lack_of_dpa_or_invalid_transfer = True
            notes.append(f"{activity.id} declara transferencia internacional sin mecanismo.")

    for vendor in linked_vendors or []:
        if vendor.dpa_status in {"missing", "expired"}:
            agg.lack_of_dpa_or_invalid_transfer = True
            notes.append(f"Proveedor {vendor.id} tiene DPA '{vendor.dpa_status}'.")
            break

    return {
        "scenario_name": suggested_name[:160],
        "seriousness_level": seriousness,
        "aggravating": agg.model_dump(),
        "mitigating": mit.model_dump(),
        "rationale_notes": notes,
    }
