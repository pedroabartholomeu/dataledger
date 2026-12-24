from datetime import UTC, datetime
from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator

DPIAOutcome = Literal["dpia_required", "dpia_recommended", "dpia_not_required"]
DPIADecision = Literal["pending", "confirmed_required", "exempted_with_rationale"]
DPIARuleId = Literal["R-DPIA-01", "R-DPIA-02", "R-DPIA-03"]
DPIACriterionSource = Literal["rat_inherited", "screening_input", "aepd_mandatory"]


class DPIAScreeningInput(BaseModel):
    evaluation_or_scoring: bool = False
    automated_decision_legal_effect: bool = False
    systematic_monitoring: bool = False
    large_scale: bool = False
    dataset_matching_or_combining: bool = False
    vulnerable_subjects: bool = False
    innovative_tech_or_ai: bool = False
    prevents_right_or_service: bool = False
    biometric_or_genetic_identification: bool = False
    geolocation_tracking: bool = False
    justification_notes: str = ""


class DPIAMatchedCriterion(BaseModel):
    code: str
    label: str
    source: DPIACriterionSource
    explanation: str


class DPIAScreeningResult(BaseModel):
    screening_id: str = Field(..., min_length=1)
    activity_id: str = Field(..., min_length=1)
    rules_version: str = "1.0.0"
    evaluated_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))
    input_snapshot: DPIAScreeningInput
    inherited_rat_signals: list[str] = Field(default_factory=list)
    matched_criteria: list[DPIAMatchedCriterion] = Field(default_factory=list)
    criteria_count: int
    mandatory_aepd_trigger: bool = False
    rule_triggered: DPIARuleId
    outcome: DPIAOutcome
    dpo_decision: DPIADecision = "pending"
    dpo_rationale: str | None = None
    decided_by: str | None = None
    decided_at_utc: datetime | None = None
    requires_human_review: bool = True


class DPIADecisionRequest(BaseModel):
    dpo_decision: DPIADecision
    dpo_rationale: str = ""
    decided_by: str = Field(default="DPO Interno", min_length=2)

    @model_validator(mode="after")
    def validate_exemption_rationale(self) -> Self:
        if (
            self.dpo_decision == "exempted_with_rationale"
            and len(self.dpo_rationale.strip()) < 15
        ):
            raise ValueError(
                "La exención motivada del DPO requiere una justificación mínima de 15 caracteres."
            )
        return self
