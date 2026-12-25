from datetime import UTC, datetime
from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator

AIRole = Literal["deployer", "provider", "importer_distributor"]
AIHighRiskDomain = Literal[
    "none",
    "biometrics",
    "critical_infrastructure",
    "education_vocational",
    "employment_hr_recruitment",
    "essential_services_credit_insurance",
    "law_enforcement",
    "migration_asylum",
    "justice_democracy",
]
AIRiskTier = Literal[
    "prohibited",
    "high_risk",
    "limited_risk",
    "minimal_risk",
    "not_applicable",
]
AIActRuleId = Literal["R-AIA-01", "R-AIA-02", "R-AIA-03", "R-AIA-04", "R-AIA-05"]
AIActDecision = Literal["pending", "approved_with_controls", "blocked_or_escalated"]


class AIActAssessmentInput(BaseModel):
    uses_ai_system: bool = False
    ai_system_name: str = ""
    ai_role: AIRole = "deployer"
    is_public_authority_or_public_service: bool = False

    # Art. 5 — Prácticas prohibidas
    subliminal_or_manipulative_harm: bool = False
    exploits_vulnerability: bool = False
    social_scoring: bool = False
    biometric_categorization_sensitive: bool = False
    emotion_recognition_workplace_education: bool = False
    untargeted_facial_scraping: bool = False

    # Anexo III — Alto riesgo + excepción Art. 6.3
    high_risk_domain: AIHighRiskDomain = "none"
    profiling_natural_persons: bool = False
    art6_3_exception_claimed: bool = False

    # Art. 50 — Transparencia
    direct_human_interaction_chatbot: bool = False
    generates_synthetic_content_or_deepfakes: bool = False

    # Gobernanza
    human_oversight_defined: bool = False
    fria_completed: bool = False
    notes: str = ""


class AIActAssessmentResult(BaseModel):
    assessment_id: str = Field(..., min_length=1)
    activity_id: str = Field(..., min_length=1)
    rules_version: str = "1.0.0"
    evaluated_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))
    input_snapshot: AIActAssessmentInput
    inherited_rat_signals: list[str] = Field(default_factory=list)
    risk_tier: AIRiskTier
    fria_required: bool = False
    dpia_linkage_warning: bool = False
    art6_3_exception_overridden: bool = False
    triggered_rules: list[AIActRuleId]
    obligations_checklist: list[str] = Field(default_factory=list)
    explanation: str
    dpo_decision: AIActDecision = "pending"
    dpo_rationale: str | None = None
    decided_by: str | None = None
    decided_at_utc: datetime | None = None
    requires_human_review: bool = True


class AIActDecisionRequest(BaseModel):
    dpo_decision: AIActDecision
    dpo_rationale: str = ""
    decided_by: str = Field(default="DPO Interno", min_length=2)

    @model_validator(mode="after")
    def validate_decision_rationale(self) -> Self:
        if (
            self.dpo_decision in {"approved_with_controls", "blocked_or_escalated"}
            and len(self.dpo_rationale.strip()) < 15
        ):
            raise ValueError(
                "Aprobar con controles o bloquear/escalar requiere una motivación mínima de 15 caracteres."
            )
        return self
