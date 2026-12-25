from typing import Literal

from pydantic import BaseModel, Field, field_validator

LegalBasisCandidate = Literal[
    "contract",
    "legal_obligation",
    "consent",
    "legitimate_interest",
    "public_interest",
]
GateVerdict = Literal[
    "fast_track_low_risk",
    "conditional_approval_controls_required",
    "hold_mandatory_assessments_before_launch",
]
GateDecision = Literal[
    "pending",
    "approved_to_launch",
    "blocked_pending_remediation",
]
GateObligationCode = Literal[
    "rat_registration",
    "dpa_art28",
    "tia_schrems_ii",
    "dpia_screening_and_full",
    "lia_art6_1_f",
    "ai_act_classification",
    "toms_art32_review",
    "retention_art32_schedule",
    "layered_notice_art11",
]


class GateObligationItem(BaseModel):
    code: GateObligationCode
    title: str
    legal_ref: str
    blocking: bool
    target_route: str
    rationale: str


class PrivacyGateInput(BaseModel):
    project_name: str = Field(..., min_length=3, max_length=160)
    business_area: str = Field(..., min_length=2, max_length=80)
    summary: str = Field(default="", max_length=1500)
    target_launch_utc: str | None = None
    processes_personal_data: bool = True
    involves_special_categories_or_minors: bool = False
    legal_basis_candidate: LegalBasisCandidate = "contract"
    uses_external_vendor_or_saas: bool = False
    vendor_name_candidate: str = Field(default="", max_length=120)
    vendor_country_code: str = Field(default="ES", max_length=4)
    involves_profiling_or_large_scale_monitoring: bool = False
    uses_ai_or_automated_decisions: bool = False
    long_term_data_retention: bool = False
    handles_critical_operational_service: bool = False

    @field_validator("vendor_country_code")
    @classmethod
    def normalize_country_code(cls, value: str) -> str:
        return value.strip().upper()


class PrivacyGateDecisionInput(BaseModel):
    decision: Literal["approved_to_launch", "blocked_pending_remediation"]
    rationale: str = Field(..., min_length=5, max_length=1500)
    actor: str = Field(default="dpo", min_length=2, max_length=60)


class ProvisionedEntities(BaseModel):
    rat_activity_id: str | None = None
    vendor_id: str | None = None
    retention_activity_id: str | None = None
    capa_ids: list[str] = Field(default_factory=list)
    provisioned_at_utc: str | None = None
    already_provisioned: bool = False


class PrivacyGateAssessment(BaseModel):
    gate_id: str
    input_snapshot: PrivacyGateInput
    rules_version: str
    evaluated_at_utc: str
    gate_verdict: GateVerdict
    required_obligations: list[GateObligationItem] = Field(default_factory=list)
    triggered_rules: list[str] = Field(default_factory=list)
    dpo_decision: GateDecision = "pending"
    dpo_rationale: str = ""
    decided_at_utc: str | None = None
    provisioned_entities: ProvisionedEntities | None = None
    requires_human_review: bool = True
