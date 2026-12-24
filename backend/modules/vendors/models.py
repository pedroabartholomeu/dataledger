from datetime import UTC, date, datetime
from typing import Literal, Self

from pydantic import BaseModel, Field, field_validator, model_validator

DPAStatus = Literal["signed", "in_negotiation", "missing", "expired"]
VendorCriticality = Literal["low", "medium", "high"]
VendorRuleId = Literal["R-VND-01", "R-VND-02", "R-VND-03", "R-VND-04", "R-VND-05", "R-VND-06"]
VendorSeverity = Literal["critical", "high", "medium"]


class SubprocessorItem(BaseModel):
    name: str = Field(..., min_length=2)
    country: str = Field(..., min_length=2, max_length=2)
    purpose: str = Field(..., min_length=2)

    @field_validator("country")
    @classmethod
    def normalize_country(cls, value: str) -> str:
        return value.strip().upper()


class Art28Checklist(BaseModel):
    documented_instructions: bool = False
    confidentiality_commitment: bool = False
    security_art32: bool = False
    subprocessor_authorization: bool = False
    dsar_and_breach_assistance: bool = False
    breach_notification_hours: int | None = Field(default=None, ge=1, le=168)
    deletion_or_return_on_exit: bool = False
    audit_rights: bool = False


class VendorProcessor(BaseModel):
    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=2)
    service_category: str = Field(..., min_length=2)
    country: str = Field(..., min_length=2, max_length=2)
    processing_locations: list[str] = Field(default_factory=list)
    linked_rat_ids: list[str] = Field(default_factory=list)
    dpa_status: DPAStatus = "missing"
    dpa_signed_at: date | None = None
    dpa_review_cycle_months: int = Field(default=12, ge=1, le=36)
    last_assessed_at: date
    subprocessors: list[SubprocessorItem] = Field(default_factory=list)
    art28_clauses_checklist: Art28Checklist = Field(default_factory=Art28Checklist)
    international_transfer: bool = False
    transfer_safeguard: str | None = None
    transfer_documentation_ref: str | None = None
    criticality: VendorCriticality = "medium"
    rules_version: str = "1.0.0"

    @field_validator("country")
    @classmethod
    def normalize_country(cls, value: str) -> str:
        return value.strip().upper()

    @field_validator("processing_locations")
    @classmethod
    def normalize_locations(cls, values: list[str]) -> list[str]:
        return [v.strip().upper() for v in values if v.strip()]

    @model_validator(mode="after")
    def validate_dates(self) -> Self:
        today = date.today()
        if self.last_assessed_at > today:
            raise ValueError("last_assessed_at no puede ser una fecha futura")
        if self.dpa_signed_at is not None and self.dpa_signed_at > today:
            raise ValueError("dpa_signed_at no puede ser una fecha futura")
        return self


class VendorAssessmentEvent(BaseModel):
    event_id: str = Field(..., min_length=1)
    vendor_id: str = Field(..., min_length=1)
    actor: str = Field(..., min_length=2)
    created_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))
    event_type: str = Field(..., min_length=2)
    notes: str = Field(..., min_length=10)


class VendorSignal(BaseModel):
    vendor_id: str
    rule_triggered: VendorRuleId
    severity: VendorSeverity
    legal_ref: str
    explanation: str
    affected_rat_ids: list[str] = Field(default_factory=list)
    requires_human_review: bool = True
