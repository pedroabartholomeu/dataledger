from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field

LIAOutcome = Literal[
    "lia_passed",
    "lia_passed_with_safeguards",
    "lia_failed_rely_on_other_basis",
]
LIADecision = Literal["pending", "approved", "rejected_change_basis"]


class LIAAssessmentInput(BaseModel):
    legitimate_interest_specific_and_real: bool = True
    interest_description: str = Field(default="", max_length=2000)
    strictly_necessary: bool = True
    less_intrusive_alternative_exists: bool = False
    reasonable_expectation_by_subject: bool = True
    involves_vulnerable_or_minors: bool = False
    involves_special_categories: bool = False
    clear_opt_out_mechanism: bool = True
    additional_safeguards_applied: bool = False
    safeguards_notes: str = Field(default="", max_length=2000)


class LIAAssessmentResult(BaseModel):
    lia_id: str
    activity_id: str
    basis_is_legitimate_interest: bool
    rules_version: str
    evaluated_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))
    outcome: LIAOutcome
    triggered_rules: list[str] = Field(default_factory=list)
    explanation: str
    dpo_decision: LIADecision = "pending"
    dpo_rationale: str | None = None
    decided_by: str | None = None
    decided_at_utc: datetime | None = None
    input_snapshot: LIAAssessmentInput
    requires_human_review: bool = True


class LIADecisionRequest(BaseModel):
    dpo_decision: LIADecision
    dpo_rationale: str = Field(default="", max_length=2000)
    decided_by: str = Field(..., min_length=2, max_length=120)
