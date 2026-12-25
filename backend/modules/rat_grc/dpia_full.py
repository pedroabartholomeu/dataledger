from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field

RiskLevel = Literal["low", "medium", "high", "critical"]
DPIAFullDecision = Literal["pending", "approved", "consultation_aepd_initiated", "rejected"]

ALLOWED_MITIGATION_CONTROLS = {
    "encryption_at_rest",
    "encryption_in_transit",
    "mfa_enforced",
    "least_privilege_rbac",
    "immutable_backups",
    "access_logging",
    "restore_tested",
    "pseudonymization",
}


class RiskDimensionScore(BaseModel):
    probability: int = Field(default=2, ge=1, le=4)
    impact: int = Field(default=2, ge=1, le=4)

    @property
    def score(self) -> int:
        return self.probability * self.impact


class DPIAFullInput(BaseModel):
    purpose_necessity_justified: bool = True
    data_minimization_verified: bool = True
    retention_proportionate: bool = True
    subject_rights_mechanisms: bool = True
    confidentiality: RiskDimensionScore = Field(default_factory=RiskDimensionScore)
    integrity: RiskDimensionScore = Field(default_factory=RiskDimensionScore)
    rights_freedoms: RiskDimensionScore = Field(default_factory=RiskDimensionScore)
    mitigation_controls: list[str] = Field(default_factory=list)
    consultation_notes: str = Field(default="", max_length=2000)


class DPIAFullResult(BaseModel):
    assessment_id: str
    activity_id: str
    rules_version: str
    evaluated_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))
    inherent_score: int
    inherent_level: RiskLevel
    residual_score: int
    residual_level: RiskLevel
    mitigation_reduction: int
    prior_consultation_art36_required: bool
    triggered_rules: list[str] = Field(default_factory=list)
    explanation: str
    dpo_decision: DPIAFullDecision = "pending"
    dpo_rationale: str | None = None
    decided_by: str | None = None
    decided_at_utc: datetime | None = None
    input_snapshot: DPIAFullInput
    requires_human_review: bool = True


class DPIAFullDecisionRequest(BaseModel):
    dpo_decision: DPIAFullDecision
    dpo_rationale: str = Field(default="", max_length=2000)
    decided_by: str = Field(..., min_length=2, max_length=120)
