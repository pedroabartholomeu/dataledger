from datetime import UTC, date, datetime
from enum import Enum
from typing import Any, Literal, Self

from pydantic import BaseModel, Field, model_validator


class DSARRightType(str, Enum):
    ACCESS = "access"
    RECTIFICATION = "rectification"
    ERASURE = "erasure"
    RESTRICTION = "restriction"
    PORTABILITY = "portability"
    OBJECTION = "objection"
    AUTOMATED_DECISION = "automated_decision"


class DSARStatus(str, Enum):
    RECEIVED = "received"
    IDENTITY_CHECK = "identity_check"
    IN_PROGRESS = "in_progress"
    EXTENDED = "extended"
    RESPONDED = "responded"
    REFUSED = "refused"
    CLOSED = "closed"


class IdentityStatus(str, Enum):
    NOT_REQUIRED = "not_required"
    PENDING = "pending"
    VERIFIED = "verified"
    FAILED = "failed"


class DSARRuleAlert(BaseModel):
    rule_triggered: Literal["R-DSAR-01", "R-DSAR-02", "R-DSAR-03", "R-DSAR-04", "R-DSAR-05"]
    severity: Literal["critical", "high", "medium"]
    legal_ref: str
    explanation: str
    requires_human_review: bool = True


SLAStatus = Literal["on_track", "due_soon", "overdue", "met", "breached"]


class DSARDeadlineEvaluation(BaseModel):
    base_due_date: date
    effective_due_date: date
    days_elapsed: int
    days_remaining: int | None = None
    sla_status: SLAStatus
    extension_valid: bool | None = None
    legal_basis_note: str


class DSAREventRecord(BaseModel):
    event_id: str = Field(..., min_length=1)
    request_id: str = Field(..., min_length=1)
    event_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))
    actor: str = Field(..., min_length=2)
    action: str = Field(..., min_length=2)
    note: str = Field(..., min_length=10)


class DSARRequest(BaseModel):
    request_id: str = Field(..., min_length=1)
    requester_ref: str = Field(..., min_length=1)
    right_type: DSARRightType
    department_assigned: str = Field(..., min_length=2)
    channel: Literal["email", "web_form", "postal", "in_person"] = "web_form"
    received_at: date
    identity_status: IdentityStatus = IdentityStatus.PENDING
    identity_verified_at: date | None = None
    status: DSARStatus = DSARStatus.RECEIVED
    extended: bool = False
    extension_notified_at: date | None = None
    extension_reason: str | None = None
    responded_at: date | None = None
    refusal_basis: str | None = None
    linked_rat_ids: list[str] = Field(default_factory=list)
    lodge_lock_art32_lopdgdd: bool = False
    summary_note: str = ""
    rules_version: str = "1.0.0"

    @model_validator(mode="after")
    def validate_chronology(self) -> Self:
        if self.responded_at is not None and self.responded_at < self.received_at:
            raise ValueError("responded_at no puede ser anterior a received_at")
        if self.extension_notified_at is not None and self.extension_notified_at < self.received_at:
            raise ValueError("extension_notified_at no puede ser anterior a received_at")
        if self.identity_verified_at is not None and self.identity_verified_at < self.received_at:
            raise ValueError("identity_verified_at no puede ser anterior a received_at")
        return self


class DepartmentBottleneckMetric(BaseModel):
    department: str
    total_requests: int
    open_requests: int
    overdue_count: int
    extended_count: int
    avg_resolution_days: float | None = None
    sla_compliance_pct: float
    is_bottleneck: bool


class PrivacyOpsExecutiveKPIs(BaseModel):
    generated_on: date
    rat_total_activities: int
    rat_critical_findings: int
    rat_validated_pct: float
    rat_dpia_required: int = 0
    rat_dpia_pending_decisions: int = 0
    rat_dpia_art36_required: int = 0
    rat_lia_missing_or_failed: int = 0
    rat_toms_critical_gaps: int = 0
    rat_ai_act_prohibited: int = 0
    rat_ai_act_high_risk: int = 0
    rat_ai_act_fria_pending: int = 0
    shadow_total_scans: int
    shadow_critical_findings: int
    shadow_pending_dispositions: int
    incidents_total_tickets: int
    incidents_urgent_clocks: int
    incidents_high_risk: int
    dsar_total_requests: int
    dsar_open_requests: int
    dsar_overdue_count: int
    dsar_sla_compliance_pct: float
    dsar_avg_resolution_days: float | None = None
    dsar_extension_rate_pct: float
    vendors_total: int = 0
    vendors_dpa_gaps: int = 0
    vendors_critical_signals: int = 0
    vendors_rat_impacted: int = 0
    vendors_tia_high_risk: int = 0
    vendors_tia_blocked: int = 0
    vendors_nis2_security_gaps: int = 0
    capa_open_count: int = 0
    capa_overdue_count: int = 0
    retention_overdue_count: int = 0
    training_expired_count: int = 0
    training_avg_completion_pct: float = 0.0
    privacy_gate_total: int = 0
    privacy_gate_pending: int = 0
    privacy_gate_hold: int = 0
    opinions_total: int = 0
    opinions_risk_assumed_count: int = 0
    framework_scores: list[dict[str, Any]] = Field(default_factory=list)
    department_bottlenecks: list[DepartmentBottleneckMetric] = Field(default_factory=list)
