from datetime import UTC, date, datetime
from enum import Enum
from typing import Literal, Self

from pydantic import BaseModel, Field, field_validator, model_validator

from backend.core.legal_catalog import TECHNICAL_CONTROLS_CATALOG

SPECIAL_CATEGORY_KEYWORDS = (
    "salud",
    "clínic",
    "clinic",
    "biométric",
    "biometric",
    "genétic",
    "genetic",
    "religión",
    "religion",
    "sindical",
    "orientación sexual",
    "orientacion sexual",
    "origen étnico",
    "origen etnico",
    "polític",
    "politic",
)


class LegalBasisArt6(str, Enum):
    CONSENT = "art_6_1_a"
    CONTRACT = "art_6_1_b"
    LEGAL_OBLIGATION = "art_6_1_c"
    VITAL_INTERESTS = "art_6_1_d"
    PUBLIC_INTEREST = "art_6_1_e"
    LEGITIMATE_INTEREST = "art_6_1_f"


class PurposeLegalBasis(BaseModel):
    purpose: str = Field(..., min_length=3)
    legal_basis_code: LegalBasisArt6
    legal_basis_detail: str | None = None


class ControlAssessment(BaseModel):
    control_id: str
    status: Literal["implemented", "partial", "planned", "not_applicable"] = "implemented"
    justification: str | None = None
    evidence_ref: str | None = None

    @field_validator("control_id")
    @classmethod
    def validate_known_control(cls, value: str) -> str:
        if value not in TECHNICAL_CONTROLS_CATALOG:
            raise ValueError(f"Control técnico desconocido: {value}")
        return value

    @model_validator(mode="after")
    def validate_not_applicable_justification(self) -> Self:
        if self.status == "not_applicable" and len((self.justification or "").strip()) < 15:
            raise ValueError(
                "Los controles marcados como 'not_applicable' requieren justificación (mín. 15 caracteres)"
            )
        return self


class DPOReviewRecord(BaseModel):
    review_id: str = Field(..., min_length=1)
    activity_id: str = Field(..., min_length=1)
    reviewer: str = Field(..., min_length=2)
    reviewed_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))
    rules_version: str
    decision: Literal["approved", "risk_accepted", "remediation_required"]
    rationale: str = Field(..., min_length=10)
    covered_signal_ids: list[str] = Field(default_factory=list)


class TreatmentActivity(BaseModel):
    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=2)
    department: str = Field(..., min_length=2)
    controller_name: str = "Organización Demo (FICTICIA)"
    controller_contact: str = "privacidad@demo.invalid"
    dpo_contact: str | None = None
    purpose_bases: list[PurposeLegalBasis] = Field(default_factory=list)
    purpose: str = ""
    legal_basis: str = ""
    special_category_basis: str | None = None
    data_subjects: list[str] = Field(default_factory=list)
    data_categories: list[str] = Field(default_factory=list)
    recipients: list[str] = Field(default_factory=list)
    has_special_categories: bool = False
    involves_minors: bool = False
    involves_financial_data: bool = False
    international_transfers: bool = False
    transfer_destinations: list[str] = Field(default_factory=list)
    transfer_mechanism: str | None = None
    retention_period: str = ""
    review_cycle_months: int = Field(default=12, ge=1, le=60)
    last_reviewed_at: date
    implemented_controls: list[str] = Field(default_factory=list)
    control_assessments: list[ControlAssessment] = Field(default_factory=list)
    dpo_validated: bool = False
    validated_by: str | None = None
    validated_at: date | None = None

    @field_validator("last_reviewed_at")
    @classmethod
    def validate_last_reviewed_not_future(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("La fecha de última revisión no puede estar en el futuro")
        return value

    @field_validator("implemented_controls")
    @classmethod
    def validate_known_controls(cls, value: list[str]) -> list[str]:
        unknown = [ctrl_id for ctrl_id in value if ctrl_id not in TECHNICAL_CONTROLS_CATALOG]
        if unknown:
            raise ValueError(f"Controles técnicos desconocidos: {', '.join(unknown)}")
        return value

    @model_validator(mode="after")
    def validate_art30_consistency(self) -> Self:
        if not self.has_special_categories:
            for category in self.data_categories:
                lower = category.lower()
                if any(keyword in lower for keyword in SPECIAL_CATEGORY_KEYWORDS):
                    raise ValueError(
                        f"La categoría '{category}' implica datos Art. 9; marque has_special_categories=True"
                    )

        if self.international_transfers:
            has_destinations = any(dest.strip() for dest in self.transfer_destinations)
            has_mechanism = bool((self.transfer_mechanism or "").strip())
            if not has_destinations or not has_mechanism:
                raise ValueError(
                    "Las transferencias internacionales requieren destinos y mecanismo de salvaguarda"
                )

        if self.purpose_bases:
            if not self.purpose.strip():
                self.purpose = "; ".join(pb.purpose for pb in self.purpose_bases)
            if not self.legal_basis.strip():
                self.legal_basis = "; ".join(
                    pb.legal_basis_detail or pb.legal_basis_code.value for pb in self.purpose_bases
                )
        elif not self.purpose.strip():
            raise ValueError("Debe indicar al menos una finalidad en 'purpose' o 'purpose_bases'")

        return self

    def effective_implemented_controls(self) -> set[str]:
        assessed = {c.control_id for c in self.control_assessments if c.status == "implemented"}
        return set(self.implemented_controls) | assessed


class ControlGapFinding(BaseModel):
    treatment_id: str
    rule_triggered: str
    severity: Literal["critical", "high", "medium"]
    control_id: str | None = None
    legal_ref: str
    explanation: str
    requires_human_review: bool = True
