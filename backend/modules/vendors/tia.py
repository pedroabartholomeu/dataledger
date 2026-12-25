from datetime import UTC, datetime
from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator

# 14 jurisdicciones con decisión de adecuación UE vigente (Art. 45 RGPD).
# EE. UU. ("US") queda fuera del conjunto base y exige eu_us_dpf_certified=True.
ADEQUACY_COUNTRY_CODES: frozenset[str] = frozenset(
    {
        "AD",  # Andorra
        "AR",  # Argentina
        "CA",  # Canadá (organizaciones comerciales)
        "FO",  # Islas Feroe
        "GG",  # Guernsey
        "IL",  # Israel
        "IM",  # Isla de Man
        "JP",  # Japón
        "JE",  # Jersey
        "NZ",  # Nueva Zelanda
        "KR",  # Corea del Sur
        "CH",  # Suiza
        "GB",  # Reino Unido
        "UY",  # Uruguay
    }
)

TransferMechanism = Literal[
    "adequacy_art_45",
    "eu_us_dpf",
    "scc_art_46",
    "bcr_art_47",
    "derogation_art_49",
    "none",
]
GovernmentAccessRisk = Literal["low", "medium", "high"]
TIAOutcome = Literal[
    "transfer_allowed_adequate",
    "transfer_allowed_with_measures",
    "transfer_high_risk_action_required",
    "transfer_blocked_unmitigated",
]
TIARuleId = Literal["R-TIA-01", "R-TIA-02", "R-TIA-03", "R-TIA-04"]
TIADecision = Literal["pending", "approved", "suspended"]


class SupplementaryTechnicalMeasures(BaseModel):
    e2e_encryption_eu_keys: bool = False
    pseudonymization_pre_transfer: bool = False
    split_processing: bool = False


class SupplementaryContractualMeasures(BaseModel):
    transparency_report_commitment: bool = False
    challenge_unlawful_requests: bool = False
    notify_subject_if_permitted: bool = False


class TIAAssessmentInput(BaseModel):
    transfer_mechanism: TransferMechanism = "none"
    eu_us_dpf_certified: bool = False
    government_access_risk: GovernmentAccessRisk = "medium"
    supplementary_technical_measures: SupplementaryTechnicalMeasures = Field(
        default_factory=SupplementaryTechnicalMeasures
    )
    supplementary_contractual_measures: SupplementaryContractualMeasures = Field(
        default_factory=SupplementaryContractualMeasures
    )
    notes: str = ""


class TIAAssessmentResult(BaseModel):
    tia_id: str = Field(..., min_length=1)
    vendor_id: str = Field(..., min_length=1)
    rules_version: str = "1.0.0"
    evaluated_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))
    input_snapshot: TIAAssessmentInput
    non_eea_countries: list[str] = Field(default_factory=list)
    adequate_countries: list[str] = Field(default_factory=list)
    non_adequate_countries: list[str] = Field(default_factory=list)
    inherited_sensitive_rat_ids: list[str] = Field(default_factory=list)
    outcome: TIAOutcome
    triggered_rules: list[TIARuleId]
    explanation: str
    dpo_decision: TIADecision = "pending"
    dpo_rationale: str | None = None
    decided_by: str | None = None
    decided_at_utc: datetime | None = None
    requires_human_review: bool = True


class TIADecisionRequest(BaseModel):
    dpo_decision: TIADecision
    dpo_rationale: str = ""
    decided_by: str = Field(default="DPO Interno", min_length=2)

    @model_validator(mode="after")
    def validate_decision_rationale(self) -> Self:
        if (
            self.dpo_decision in {"approved", "suspended"}
            and len(self.dpo_rationale.strip()) < 15
        ):
            raise ValueError(
                "Aprobar o suspender una transferencia requiere una motivación mínima de 15 caracteres."
            )
        return self
