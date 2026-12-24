from datetime import UTC, datetime
from typing import Literal, Self

from pydantic import BaseModel, Field, field_validator, model_validator

ENISA_METHODOLOGY_REF = (
    "ENISA Recommendations for a methodology of the assessment of severity "
    "of personal data breaches (v1.0) / Guía AEPD"
)


def _ensure_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


class CIABreachImpact(BaseModel):
    confidentiality: bool = False
    integrity: bool = False
    availability: bool = False
    encryption_at_rest_intact: bool = False
    backup_recovery_verified: bool = False


class ENISARiskBreakdown(BaseModel):
    dpc_score: float = Field(..., ge=1.0, le=4.0)
    ei_score: float = Field(..., ge=0.25, le=1.0)
    cb_score: float = Field(..., ge=0.0, le=1.5)
    total_score: float = Field(..., ge=0.0)
    risk_level: Literal["low", "medium", "high", "very_high"]
    factor_explanations: list[str] = Field(default_factory=list)
    methodology_ref: str = ENISA_METHODOLOGY_REF


DeadlineStatus = Literal[
    "not_applicable",
    "pending_awareness",
    "active",
    "due_soon",
    "overdue",
    "submitted",
    "exempted",
]


class RegulatoryDeadline(BaseModel):
    clock_id: Literal["NIS2-24H", "NIS2-72H", "RGPD-72H", "RGPD-ART34", "RGPD-ART33-5"]
    regime: Literal["NIS2", "RGPD"]
    obligation_name: str
    applies: bool
    applicability_reason: str
    trigger_event: str
    trigger_timestamp_utc: datetime | None = None
    due_at_utc: datetime | None = None
    remaining_hours: float | None = None
    status: DeadlineStatus
    extension_or_exception_note: str | None = None
    requires_human_validation: bool = True


class RATControlCrossCheck(BaseModel):
    rat_id: str
    rat_found: bool
    rat_name: str | None = None
    missing_controls: list[str] = Field(default_factory=list)
    triggered_rat_rules: list[str] = Field(default_factory=list)
    note: str = ""


class IncidentDecisionRecord(BaseModel):
    decision_id: str = Field(..., min_length=1)
    incident_id: str = Field(..., min_length=1)
    decided_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))
    decided_by: str = Field(..., min_length=2)
    role: Literal["DPO", "CISO", "Joint_SOC_DPO"]
    notify_aepd: bool
    notify_csirt_nis2: bool
    notify_data_subjects: bool
    phased_delivery_art33_4: bool = False
    rationale: str = Field(..., min_length=15)
    rules_version: str = "1.0.0"

    @field_validator("decided_at_utc")
    @classmethod
    def normalize_decided_utc(cls, value: datetime) -> datetime:
        return _ensure_utc(value) or value


class SecurityIncidentTicket(BaseModel):
    incident_id: str = Field(..., min_length=1)
    title: str = Field(..., min_length=3)
    source_system: str = Field(..., min_length=2)
    detected_at_utc: datetime
    controller_awareness_at_utc: datetime | None = None
    nis2_significant_awareness_at_utc: datetime | None = None
    entity_in_nis2_scope: bool = False
    is_significant_service_disruption: bool = False
    affects_personal_data: bool = True
    linked_rat_ids: list[str] = Field(default_factory=list)
    affected_data_categories: list[str] = Field(default_factory=list)
    has_special_categories_art9: bool = False
    involves_minors: bool = False
    involves_financial_data: bool = False
    estimated_affected_subjects: int = Field(default=0, ge=0)
    cia_impact: CIABreachImpact = Field(default_factory=CIABreachImpact)
    malicious_intent: bool = False
    containment_status: Literal["investigating", "contained", "eradicated", "closed"] = "investigating"
    technical_summary: str = ""
    rules_version: str = "1.0.0"

    @field_validator(
        "detected_at_utc",
        "controller_awareness_at_utc",
        "nis2_significant_awareness_at_utc",
    )
    @classmethod
    def normalize_timestamps_utc(cls, value: datetime | None) -> datetime | None:
        return _ensure_utc(value)

    @model_validator(mode="after")
    def validate_chronology(self) -> Self:
        if (
            self.controller_awareness_at_utc is not None
            and self.controller_awareness_at_utc < self.detected_at_utc
        ):
            raise ValueError(
                "controller_awareness_at_utc no puede ser anterior a detected_at_utc"
            )
        if (
            self.nis2_significant_awareness_at_utc is not None
            and self.nis2_significant_awareness_at_utc < self.detected_at_utc
        ):
            raise ValueError(
                "nis2_significant_awareness_at_utc no puede ser anterior a detected_at_utc"
            )
        return self
