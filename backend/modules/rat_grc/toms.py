from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field

ENSCategory = Literal["no_aplica", "basico", "medio", "alto"]


class TOMSControlsInput(BaseModel):
    encryption_at_rest: bool = False
    encryption_in_transit: bool = False
    mfa_enforced: bool = False
    least_privilege_rbac: bool = False
    immutable_backups: bool = False
    access_logging: bool = False
    restore_tested: bool = False
    pseudonymization: bool = False
    ens_category_reference: ENSCategory = "no_aplica"
    notes: str = Field(default="", max_length=2000)


class TOMSControlsRecord(TOMSControlsInput):
    activity_id: str
    updated_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))


class TOMSSignal(BaseModel):
    rule_triggered: Literal["R-TOM-01", "R-TOM-02", "R-TOM-03"]
    severity: Literal["critical", "high", "medium"]
    legal_ref: str
    explanation: str
    requires_human_review: bool = True
