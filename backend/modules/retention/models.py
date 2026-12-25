from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field

PrescriptionBasis = Literal[
    "fiscal_4y",
    "civil_5y",
    "mercantil_6y",
    "laboral_4y",
    "administrativo_3y",
    "custom",
]
LifecycleState = Literal["active", "blocked_art32", "suppressed_archived"]
RetentionCertType = Literal["block_art32", "definitive_deletion"]
RetentionAlertStatus = Literal[
    "on_track",
    "block_due_soon",
    "block_overdue",
    "deletion_due_soon",
    "deletion_overdue",
]

PRESCRIPTION_DEFAULT_YEARS: dict[str, int] = {
    "fiscal_4y": 4,
    "civil_5y": 5,
    "mercantil_6y": 6,
    "laboral_4y": 4,
    "administrativo_3y": 3,
    "custom": 5,
}


class RetentionScheduleInput(BaseModel):
    active_period_label: str = Field(default="Relacion contractual / vigencia del servicio", max_length=160)
    next_block_review_utc: str | None = None
    prescription_basis: PrescriptionBasis = "civil_5y"
    prescription_years: int = Field(default=5, ge=0, le=30)
    scheduled_deletion_utc: str | None = None
    lifecycle_state: LifecycleState = "active"
    custodian_role: str = Field(default="Legal", min_length=2, max_length=60)
    notes: str = Field(default="", max_length=2000)


class RetentionScheduleRecord(RetentionScheduleInput):
    activity_id: str
    updated_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))


class RetentionCertificateCreate(BaseModel):
    cert_type: RetentionCertType
    executed_by_role: str = Field(default="Legal", min_length=2, max_length=60)
    technical_method: str = Field(..., min_length=3, max_length=300)
    scope_summary: str = Field(..., min_length=3, max_length=500)
    notes: str = Field(default="", max_length=2000)


class RetentionCertificate(RetentionCertificateCreate):
    cert_id: str
    activity_id: str
    executed_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))


class RetentionEvaluation(BaseModel):
    alert_status: RetentionAlertStatus
    rule_triggered: Literal["R-RET-01", "R-RET-02", "R-RET-03", "R-RET-04"] | None = None
    severity: Literal["ok", "medium", "critical"]
    days_to_milestone: int | None = None
    explanation: str
    requires_human_review: bool = True
