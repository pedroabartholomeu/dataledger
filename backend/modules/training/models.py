from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field

TrainingScope = Literal[
    "rgpd_lopdgdd",
    "ciberseguridad_phishing",
    "ens_iso27001",
    "eu_ai_act",
    "canal_etico",
]
TrainingStatus = Literal["valid", "renewal_due_soon", "expired"]


class TrainingSessionCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=160)
    target_group: str = Field(..., min_length=2, max_length=80)
    regulatory_scope: TrainingScope = "rgpd_lopdgdd"
    delivered_at_utc: str
    renewal_period_months: int = Field(default=12, ge=1, le=36)
    next_renewal_utc: str | None = None
    attendee_count: int = Field(..., ge=0)
    target_headcount: int = Field(..., ge=1)
    evidence_reference: str = Field(default="", max_length=160)
    notes: str = Field(default="", max_length=2000)


class TrainingSessionUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=160)
    target_group: str | None = Field(default=None, min_length=2, max_length=80)
    regulatory_scope: TrainingScope | None = None
    delivered_at_utc: str | None = None
    renewal_period_months: int | None = Field(default=None, ge=1, le=36)
    next_renewal_utc: str | None = None
    attendee_count: int | None = Field(default=None, ge=0)
    target_headcount: int | None = Field(default=None, ge=1)
    evidence_reference: str | None = Field(default=None, max_length=160)
    notes: str | None = Field(default=None, max_length=2000)


class TrainingSessionRecord(TrainingSessionCreate):
    session_id: str
    completion_rate_pct: float
    updated_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))


class TrainingEvaluation(BaseModel):
    status: TrainingStatus
    low_completion_warning: bool
    triggered_rules: list[str] = Field(default_factory=list)
    days_to_renewal: int | None = None
    explanation: str
    requires_human_review: bool = True
