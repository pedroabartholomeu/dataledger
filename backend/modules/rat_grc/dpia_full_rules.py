from uuid import uuid4

from backend.modules.rat_grc.dpia_full import (
    ALLOWED_MITIGATION_CONTROLS,
    DPIAFullInput,
    DPIAFullResult,
    RiskLevel,
)
from backend.modules.rat_grc.models import TreatmentActivity

DPIA_FULL_RULES_VERSION = "1.0.0"

_CONTROL_WEIGHTS: dict[str, int] = {
    "encryption_at_rest": 2,
    "mfa_enforced": 2,
    "pseudonymization": 2,
    "encryption_in_transit": 1,
    "least_privilege_rbac": 1,
    "immutable_backups": 1,
    "access_logging": 1,
    "restore_tested": 1,
}


def classify_risk_level(score: int) -> RiskLevel:
    if score >= 12:
        return "critical"
    if score >= 9:
        return "high"
    if score >= 5:
        return "medium"
    return "low"


def evaluate_dpia_full(
    activity: TreatmentActivity,
    data: DPIAFullInput,
    *,
    assessment_id: str | None = None,
) -> DPIAFullResult:
    """Evalua una EIPD completa (Art. 35.7 RGPD) y la obligacion de consulta previa (Art. 36)."""
    inherent_score = max(
        data.confidentiality.score,
        data.integrity.score,
        data.rights_freedoms.score,
    )
    inherent_level = classify_risk_level(inherent_score)

    triggered_rules: list[str] = ["R-DPIA-FULL-01"]
    reasons: list[str] = [
        (
            f"Riesgo inherente maximo {inherent_score}/16 ({inherent_level}) sobre confidencialidad, "
            "integridad y derechos/libertades."
        )
    ]

    valid_controls = {c for c in data.mitigation_controls if c in ALLOWED_MITIGATION_CONTROLS}
    raw_reduction = min(6, sum(_CONTROL_WEIGHTS.get(c, 0) for c in valid_controls))

    necessity_ok = all(
        [
            data.purpose_necessity_justified,
            data.data_minimization_verified,
            data.retention_proportionate,
            data.subject_rights_mechanisms,
        ]
    )
    if not necessity_ok:
        triggered_rules.append("R-DPIA-FULL-02")
        effective_reduction = min(raw_reduction, 1)
        reasons.append(
            "Incumplimiento en necesidad/minimizacion/conservacion/derechos: "
            "reduccion de riesgo residual limitada a 1 punto."
        )
    else:
        effective_reduction = raw_reduction

    residual_score = max(1, inherent_score - effective_reduction)
    residual_level = classify_risk_level(residual_score)

    has_critical_mitigation = "encryption_at_rest" in valid_controls and (
        "mfa_enforced" in valid_controls or "least_privilege_rbac" in valid_controls
    )
    prior_art36 = residual_level == "critical" or (
        residual_level == "high" and not has_critical_mitigation
    )
    if prior_art36:
        triggered_rules.append("R-DPIA-FULL-03")
        reasons.append(
            "Riesgo residual alto/critico sin mitigacion critica suficiente: "
            "requiere consulta previa a la AEPD (Art. 36 RGPD)."
        )

    if activity.has_special_categories or activity.involves_minors:
        triggered_rules.append("R-DPIA-FULL-04")
        reasons.append(
            "Tratamiento con agravantes heredados del RAT (categorias especiales Art. 9 o menores)."
        )

    return DPIAFullResult(
        assessment_id=assessment_id or f"DPIA-FULL-{uuid4().hex[:8].upper()}",
        activity_id=activity.id,
        rules_version=DPIA_FULL_RULES_VERSION,
        inherent_score=inherent_score,
        inherent_level=inherent_level,
        residual_score=residual_score,
        residual_level=residual_level,
        mitigation_reduction=effective_reduction,
        prior_consultation_art36_required=prior_art36,
        triggered_rules=triggered_rules,
        explanation=" ".join(reasons),
        input_snapshot=data,
        requires_human_review=True,
    )
