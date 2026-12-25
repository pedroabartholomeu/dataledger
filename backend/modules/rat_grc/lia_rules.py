from uuid import uuid4

from backend.modules.rat_grc.lia import LIAAssessmentInput, LIAAssessmentResult, LIAOutcome
from backend.modules.rat_grc.models import LegalBasisArt6, TreatmentActivity

LIA_RULES_VERSION = "1.0.0"


def uses_legitimate_interest(activity: TreatmentActivity) -> bool:
    """Detecta si un tratamiento emplea la base legitimadora del Art. 6.1.f RGPD."""
    if any(pb.legal_basis_code == LegalBasisArt6.LEGITIMATE_INTEREST for pb in activity.purpose_bases):
        return True
    basis_text = activity.legal_basis.lower()
    return any(
        token in basis_text
        for token in ("6.1.f", "art_6_1_f", "interés legítimo", "interes legitimo")
    )


def evaluate_lia_assessment(
    activity: TreatmentActivity,
    data: LIAAssessmentInput,
    *,
    lia_id: str | None = None,
) -> LIAAssessmentResult:
    """Evalua los tres juicios del Test de Ponderacion (LIA - Art. 6.1.f RGPD)."""
    basis_is_li = uses_legitimate_interest(activity)
    triggered: list[str] = []
    reasons: list[str] = []

    has_art9 = data.involves_special_categories or activity.has_special_categories
    art9_missing_basis = has_art9 and not (activity.special_category_basis or "").strip()

    if (
        not data.legitimate_interest_specific_and_real
        or not data.strictly_necessary
        or data.less_intrusive_alternative_exists
        or art9_missing_basis
    ):
        triggered.append("R-LIA-01")
        if not data.legitimate_interest_specific_and_real:
            reasons.append("No se acredita un interes legitimo real, especifico y licito.")
        if not data.strictly_necessary or data.less_intrusive_alternative_exists:
            reasons.append("Falla el juicio de necesidad o existe alternativa menos intrusiva.")
        if art9_missing_basis:
            reasons.append("Concurren datos Art. 9 sin base especifica del Art. 9.2 RGPD.")
        outcome: LIAOutcome = "lia_failed_rely_on_other_basis"
    else:
        aggravating = (
            data.involves_vulnerable_or_minors
            or activity.involves_minors
            or not data.reasonable_expectation_by_subject
        )
        has_compensating = data.clear_opt_out_mechanism and data.additional_safeguards_applied
        if aggravating and not has_compensating:
            triggered.append("R-LIA-02")
            reasons.append(
                "Existen menores/vulnerables o expectativa limitada sin opt-out claro y salvaguardas adicionales."
            )
            outcome = "lia_failed_rely_on_other_basis"
        elif aggravating and has_compensating:
            triggered.append("R-LIA-03")
            reasons.append(
                "Ponderacion superada mediante salvaguardas compensatorias y mecanismo claro de oposicion."
            )
            outcome = "lia_passed_with_safeguards"
        else:
            triggered.append("R-LIA-04")
            reasons.append("Supera los juicios de idoneidad, necesidad y proporcionalidad sin agravantes.")
            outcome = "lia_passed"

    return LIAAssessmentResult(
        lia_id=lia_id or f"LIA-{uuid4().hex[:8].upper()}",
        activity_id=activity.id,
        basis_is_legitimate_interest=basis_is_li,
        rules_version=LIA_RULES_VERSION,
        outcome=outcome,
        triggered_rules=triggered,
        explanation=" ".join(reasons),
        input_snapshot=data,
        requires_human_review=True,
    )
