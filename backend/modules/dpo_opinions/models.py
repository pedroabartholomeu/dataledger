from datetime import UTC, date, datetime
from typing import Literal

from pydantic import BaseModel, Field, computed_field

OPINION_RULES_VERSION = "1.0.0"

OpinionRiskLevel = Literal["low", "medium", "high", "critical"]
ManagementDecisionStatus = Literal[
    "pending",
    "accepted",
    "partially_accepted",
    "rejected_risk_assumed",
]


def is_opinion_high_risk_assumed(
    risk_level: OpinionRiskLevel,
    management_decision: ManagementDecisionStatus,
) -> bool:
    """Regla determinista: riesgo Alto/Crítico rechazado y asumido por Dirección."""
    return management_decision == "rejected_risk_assumed" and risk_level in {"high", "critical"}


class DPOOpinionCreate(BaseModel):
    opinion_date: date = Field(default_factory=date.today)
    requesting_department: str = Field(..., min_length=2, max_length=120)
    subject: str = Field(..., min_length=3, max_length=200)
    linked_rat_ids: list[str] = Field(default_factory=list)
    linked_vendor_ids: list[str] = Field(default_factory=list)
    risk_level: OpinionRiskLevel = "medium"
    dpo_recommendation: str = Field(..., min_length=5, max_length=4000)
    legal_reference: str = Field(default="Art. 39.1.a RGPD", min_length=2, max_length=160)


class DPOOpinionDecisionUpdate(BaseModel):
    management_decision: ManagementDecisionStatus
    management_decision_date: date | None = None
    management_rationale: str = Field(default="", max_length=2000)


class DPOOpinion(BaseModel):
    opinion_id: str
    opinion_date: date
    requesting_department: str
    subject: str
    linked_rat_ids: list[str] = Field(default_factory=list)
    linked_vendor_ids: list[str] = Field(default_factory=list)
    risk_level: OpinionRiskLevel
    dpo_recommendation: str
    legal_reference: str
    management_decision: ManagementDecisionStatus = "pending"
    management_decision_date: date | None = None
    management_rationale: str = ""
    created_at_utc: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    updated_at_utc: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    requires_human_review: bool = True

    @computed_field
    @property
    def is_high_risk_assumed(self) -> bool:
        return is_opinion_high_risk_assumed(self.risk_level, self.management_decision)
