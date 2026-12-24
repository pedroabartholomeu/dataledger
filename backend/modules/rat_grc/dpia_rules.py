import uuid

from backend.modules.rat_grc.dpia import (
    DPIAMatchedCriterion,
    DPIAOutcome,
    DPIARuleId,
    DPIAScreeningInput,
    DPIAScreeningResult,
)
from backend.modules.rat_grc.models import TreatmentActivity

DPIA_RULES_VERSION = "1.0.0"


def evaluate_dpia_screening(
    activity: TreatmentActivity,
    screening_input: DPIAScreeningInput,
    screening_id: str | None = None,
) -> DPIAScreeningResult:
    """Evalúa de forma determinista el cribado previo EIPD (Art. 35 RGPD / WP248 / AEPD)."""
    wp_criteria: list[DPIAMatchedCriterion] = []
    inherited_signals: list[str] = []

    if activity.has_special_categories:
        inherited_signals.append("Categorías especiales (Art. 9 RGPD) declaradas en el RAT.")
    if activity.involves_minors:
        inherited_signals.append("Tratamiento de datos de menores declarado en el RAT.")
    if activity.international_transfers:
        inherited_signals.append(
            "Transferencia internacional declarada en el RAT (contexto de riesgo adicional)."
        )

    if screening_input.evaluation_or_scoring:
        wp_criteria.append(
            DPIAMatchedCriterion(
                code="WP248-01",
                label="Evaluación o puntuación",
                source="screening_input",
                explanation="Incluye scoring, perfilado o predicción sobre interesados.",
            )
        )
    if screening_input.automated_decision_legal_effect:
        wp_criteria.append(
            DPIAMatchedCriterion(
                code="WP248-02",
                label="Decisiones automatizadas con efecto jurídico",
                source="screening_input",
                explanation="Decisiones basadas únicamente en tratamiento automatizado (Art. 22 RGPD).",
            )
        )
    if screening_input.systematic_monitoring or screening_input.geolocation_tracking:
        wp_criteria.append(
            DPIAMatchedCriterion(
                code="WP248-03",
                label="Observación sistemática",
                source="screening_input",
                explanation="Seguimiento sistemático o control de geolocalización de interesados.",
            )
        )
    if activity.has_special_categories or screening_input.biometric_or_genetic_identification:
        source = "rat_inherited" if activity.has_special_categories else "screening_input"
        wp_criteria.append(
            DPIAMatchedCriterion(
                code="WP248-04",
                label="Datos sensibles o muy personales",
                source=source,
                explanation=(
                    "Heredado del RAT (categorías especiales Art. 9)."
                    if activity.has_special_categories
                    else "Implica identificación biométrica o genética."
                ),
            )
        )
    if screening_input.large_scale:
        wp_criteria.append(
            DPIAMatchedCriterion(
                code="WP248-05",
                label="Gran escala",
                source="screening_input",
                explanation="Volumen, número de interesados o extensión geográfica de gran escala.",
            )
        )
    if screening_input.dataset_matching_or_combining:
        wp_criteria.append(
            DPIAMatchedCriterion(
                code="WP248-06",
                label="Combinación de conjuntos de datos",
                source="screening_input",
                explanation="Asociación o cruce de bases de datos procedentes de distintos tratamientos.",
            )
        )
    if activity.involves_minors or screening_input.vulnerable_subjects:
        source = "rat_inherited" if activity.involves_minors else "screening_input"
        wp_criteria.append(
            DPIAMatchedCriterion(
                code="WP248-07",
                label="Interesados vulnerables",
                source=source,
                explanation=(
                    "Heredado del RAT (menores de edad)."
                    if activity.involves_minors
                    else "Afecta a colectivos vulnerables (pacientes, mayores, empleados)."
                ),
            )
        )
    if screening_input.innovative_tech_or_ai:
        wp_criteria.append(
            DPIAMatchedCriterion(
                code="WP248-08",
                label="Uso innovador o nuevas tecnologías / IA",
                source="screening_input",
                explanation="Despliegue de tecnologías emergentes, biometría avanzada o IA.",
            )
        )
    if screening_input.prevents_right_or_service:
        wp_criteria.append(
            DPIAMatchedCriterion(
                code="WP248-09",
                label="Impedimento de derecho o servicio",
                source="screening_input",
                explanation="Puede impedir ejercer un derecho o acceder a un servicio o contrato.",
            )
        )

    aepd_triggers: list[DPIAMatchedCriterion] = []
    if screening_input.automated_decision_legal_effect and screening_input.evaluation_or_scoring:
        aepd_triggers.append(
            DPIAMatchedCriterion(
                code="AEPD-01",
                label="Perfilado y decisiones automatizadas (Lista AEPD)",
                source="aepd_mandatory",
                explanation="Combinación de scoring y decisiones automatizadas con efectos jurídicos.",
            )
        )
    if screening_input.biometric_or_genetic_identification and screening_input.large_scale:
        aepd_triggers.append(
            DPIAMatchedCriterion(
                code="AEPD-02",
                label="Biometría / genética a gran escala (Lista AEPD)",
                source="aepd_mandatory",
                explanation="Identificación biométrica o datos genéticos tratados a gran escala.",
            )
        )
    if screening_input.geolocation_tracking and screening_input.systematic_monitoring:
        aepd_triggers.append(
            DPIAMatchedCriterion(
                code="AEPD-03",
                label="Geolocalización sistemática (Lista AEPD)",
                source="aepd_mandatory",
                explanation="Seguimiento sistemático de la ubicación de los interesados.",
            )
        )
    if activity.has_special_categories and screening_input.large_scale:
        aepd_triggers.append(
            DPIAMatchedCriterion(
                code="AEPD-04",
                label="Categorías especiales a gran escala (Lista AEPD)",
                source="aepd_mandatory",
                explanation="Datos Art. 9 RGPD heredados del RAT tratados a gran escala.",
            )
        )

    criteria_count = len(wp_criteria)
    mandatory_aepd = bool(aepd_triggers)

    rule_triggered: DPIARuleId
    outcome: DPIAOutcome
    if criteria_count >= 2 or mandatory_aepd:
        rule_triggered = "R-DPIA-01"
        outcome = "dpia_required"
    elif criteria_count == 1:
        rule_triggered = "R-DPIA-02"
        outcome = "dpia_recommended"
    else:
        rule_triggered = "R-DPIA-03"
        outcome = "dpia_not_required"

    return DPIAScreeningResult(
        screening_id=screening_id or f"DPIA-{activity.id}-{uuid.uuid4().hex[:8].upper()}",
        activity_id=activity.id,
        rules_version=DPIA_RULES_VERSION,
        input_snapshot=screening_input,
        inherited_rat_signals=inherited_signals,
        matched_criteria=[*wp_criteria, *aepd_triggers],
        criteria_count=criteria_count,
        mandatory_aepd_trigger=mandatory_aepd,
        rule_triggered=rule_triggered,
        outcome=outcome,
        requires_human_review=True,
    )
