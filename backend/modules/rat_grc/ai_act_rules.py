import uuid

from backend.modules.rat_grc.ai_act import (
    AIActAssessmentInput,
    AIActAssessmentResult,
    AIActRuleId,
    AIRiskTier,
)
from backend.modules.rat_grc.dpia import DPIAScreeningResult
from backend.modules.rat_grc.models import TreatmentActivity

AI_ACT_RULES_VERSION = "1.0.0"

ART5_PRACTICE_LABELS: list[tuple[str, str]] = [
    ("subliminal_or_manipulative_harm", "técnicas subliminales o manipuladoras con perjuicio"),
    ("exploits_vulnerability", "explotación de vulnerabilidades de personas o colectivos"),
    ("social_scoring", "puntuación social (social scoring)"),
    ("biometric_categorization_sensitive", "categorización biométrica de atributos sensibles"),
    ("emotion_recognition_workplace_education", "reconocimiento de emociones en trabajo o educación"),
    ("untargeted_facial_scraping", "extracción no dirigida de imágenes faciales"),
]


def evaluate_ai_act_assessment(
    activity: TreatmentActivity,
    ai_input: AIActAssessmentInput,
    latest_dpia: DPIAScreeningResult | None = None,
    assessment_id: str | None = None,
) -> AIActAssessmentResult:
    """Clasifica de forma determinista el riesgo según EU AI Act (Reglamento UE 2024/1689) y FRIA Art. 27."""
    inherited_signals: list[str] = []
    if activity.has_special_categories:
        inherited_signals.append("Categorías especiales (Art. 9 RGPD) declaradas en el RAT.")
    if activity.involves_minors:
        inherited_signals.append("Tratamiento de datos de menores declarado en el RAT.")
    if latest_dpia is not None:
        inherited_signals.append(
            f"Último cribado EIPD ({latest_dpia.screening_id}): outcome={latest_dpia.outcome}, "
            f"decisión={latest_dpia.dpo_decision}."
        )
    else:
        inherited_signals.append("Sin cribado EIPD (Art. 35 RGPD) registrado en este tratamiento.")

    resolved_id = assessment_id or f"AIA-{activity.id}-{uuid.uuid4().hex[:8].upper()}"

    # R-AIA-01: No aplica si el tratamiento no utiliza un sistema de IA
    if not ai_input.uses_ai_system:
        return AIActAssessmentResult(
            assessment_id=resolved_id,
            activity_id=activity.id,
            rules_version=AI_ACT_RULES_VERSION,
            input_snapshot=ai_input,
            inherited_rat_signals=inherited_signals,
            risk_tier="not_applicable",
            fria_required=False,
            dpia_linkage_warning=False,
            art6_3_exception_overridden=False,
            triggered_rules=["R-AIA-01"],
            obligations_checklist=[],
            explanation="El tratamiento no declara uso de sistemas de IA (fuera del ámbito del EU AI Act).",
            requires_human_review=True,
        )

    # R-AIA-02: Prácticas prohibidas (Art. 5)
    prohibited_hits = [label for field, label in ART5_PRACTICE_LABELS if getattr(ai_input, field)]
    if prohibited_hits:
        return AIActAssessmentResult(
            assessment_id=resolved_id,
            activity_id=activity.id,
            rules_version=AI_ACT_RULES_VERSION,
            input_snapshot=ai_input,
            inherited_rat_signals=inherited_signals,
            risk_tier="prohibited",
            fria_required=False,
            dpia_linkage_warning=False,
            art6_3_exception_overridden=False,
            triggered_rules=["R-AIA-02"],
            obligations_checklist=[
                "Detener o no desplegar el sistema de IA de forma inmediata (Art. 5 Reglamento UE 2024/1689).",
                "Escalar dictamen de bloqueo a Dirección y asesoría jurídica.",
                "Documentar evidencia de retirada o rediseño antes de reevaluar el tratamiento.",
            ],
            explanation=(
                f"Práctica prohibida detectada conforme al Art. 5 del EU AI Act: {', '.join(prohibited_hits)}."
            ),
            requires_human_review=True,
        )

    # R-AIA-03: Alto riesgo (Anexo III) y regla de excepción Art. 6.3
    has_annex_iii = ai_input.high_risk_domain != "none"
    exception_overridden = has_annex_iii and ai_input.art6_3_exception_claimed and ai_input.profiling_natural_persons
    is_high_risk = has_annex_iii and (ai_input.profiling_natural_persons or not ai_input.art6_3_exception_claimed)

    triggered_rules: list[AIActRuleId] = []
    obligations: list[str] = []
    fria_required = False
    dpia_linkage_warning = False
    risk_tier: AIRiskTier

    if is_high_risk:
        risk_tier = "high_risk"
        triggered_rules.append("R-AIA-03")
        fria_required = (
            ai_input.is_public_authority_or_public_service
            or ai_input.high_risk_domain == "essential_services_credit_insurance"
        )

        if ai_input.ai_role == "provider":
            obligations.extend(
                [
                    "Establecer sistema de gestión de riesgos, gobernanza de datos y documentación técnica (Arts. 9–11 EU AI Act).",
                    "Implantar sistema de gestión de calidad y evaluación de conformidad (Arts. 17 y 43 EU AI Act).",
                ]
            )
        elif ai_input.ai_role == "deployer":
            obligations.append(
                "Aplicar instrucciones de uso, seguimiento de funcionamiento y conservación de logs (Art. 26 EU AI Act)."
            )
        else:
            obligations.append(
                "Verificar marcado CE, documentación técnica y obligaciones de importador/distribuidor (Arts. 23–24 EU AI Act)."
            )

        if not ai_input.human_oversight_defined:
            obligations.append("Definir y documentar medidas de supervisión humana efectiva (Art. 14 EU AI Act).")
        if ai_input.high_risk_domain == "employment_hr_recruitment":
            obligations.append(
                "Informar a representantes de trabajadores y personas afectadas antes de la puesta en uso (Art. 26.7 EU AI Act)."
            )
        if fria_required and not ai_input.fria_completed:
            obligations.append(
                "Completar la Evaluación de Impacto sobre los Derechos Fundamentales — FRIA (Art. 27 EU AI Act)."
            )
        if ai_input.direct_human_interaction_chatbot or ai_input.generates_synthetic_content_or_deepfakes:
            obligations.append("Cumplir deberes de transparencia y etiquetado (Art. 50 EU AI Act).")

        # R-AIA-05: Cruce con EIPD Art. 35 RGPD
        dpia_aligned = latest_dpia is not None and (
            latest_dpia.outcome == "dpia_required" or latest_dpia.dpo_decision == "confirmed_required"
        )
        if not dpia_aligned:
            dpia_linkage_warning = True
            triggered_rules.append("R-AIA-05")
            obligations.append(
                "Alinear el cribado EIPD (Art. 35 RGPD): sistema de alto riesgo sin EIPD requerida/confirmada (Art. 26.9 EU AI Act)."
            )

        parts = [
            f"Sistema clasificado como alto riesgo (Anexo III: {ai_input.high_risk_domain})."
        ]
        if exception_overridden:
            parts.append(
                "La excepción del Art. 6.3 queda anulada automáticamente porque el sistema realiza elaboración de perfiles."
            )
        if fria_required:
            parts.append("FRIA obligatoria activada conforme al Art. 27 EU AI Act.")
        if dpia_linkage_warning:
            parts.append("Alerta R-AIA-05: incoherencia detectada frente al cribado EIPD Art. 35 RGPD.")
        explanation = " ".join(parts)
    else:
        # R-AIA-04: Riesgo limitado (Art. 50) o mínimo
        triggered_rules.append("R-AIA-04")
        if has_annex_iii and ai_input.art6_3_exception_claimed and not ai_input.profiling_natural_persons:
            obligations.append(
                "Documentar la evaluación de no-alto-riesgo antes de la puesta en servicio (Art. 6.4 EU AI Act)."
            )
        has_art50 = (
            ai_input.direct_human_interaction_chatbot
            or ai_input.generates_synthetic_content_or_deepfakes
        )
        if has_art50:
            risk_tier = "limited_risk"
            if ai_input.direct_human_interaction_chatbot:
                obligations.append(
                    "Informar de forma clara a las personas de que interactúan con un sistema de IA (Art. 50.1 EU AI Act)."
                )
            if ai_input.generates_synthetic_content_or_deepfakes:
                obligations.append(
                    "Etiquetar o marcar en formato legible el contenido sintético generado por IA (Art. 50.2 / 50.4 EU AI Act)."
                )
            explanation = (
                "Sistema clasificado como riesgo limitado con obligaciones de transparencia (Art. 50 EU AI Act)."
            )
        else:
            risk_tier = "minimal_risk"
            obligations.append(
                "Mantener medidas de alfabetización en IA para el personal implicado (Art. 4 EU AI Act)."
            )
            explanation = (
                "Sistema clasificado como riesgo mínimo sin supuestos Art. 5, Anexo III ni obligaciones Art. 50."
            )

    return AIActAssessmentResult(
        assessment_id=resolved_id,
        activity_id=activity.id,
        rules_version=AI_ACT_RULES_VERSION,
        input_snapshot=ai_input,
        inherited_rat_signals=inherited_signals,
        risk_tier=risk_tier,
        fria_required=fria_required,
        dpia_linkage_warning=dpia_linkage_warning,
        art6_3_exception_overridden=exception_overridden,
        triggered_rules=triggered_rules,
        obligations_checklist=obligations,
        explanation=explanation,
        requires_human_review=True,
    )
