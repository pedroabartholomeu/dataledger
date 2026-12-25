from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field

ENSCertLevel = Literal["none", "basico", "medio", "alto"]


class VendorSecurityPostureInput(BaseModel):
    iso_27001_certified: bool = False
    ens_certified_level: ENSCertLevel = "none"
    soc2_type2_certified: bool = False
    cert_expiry_utc: str | None = None
    supports_sso_mfa: bool = False
    pentest_last_12m: bool = False
    notes: str = Field(default="", max_length=2000)


class VendorSecurityPostureRecord(VendorSecurityPostureInput):
    vendor_id: str
    updated_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))


class VendorSecuritySignal(BaseModel):
    rule_triggered: Literal["R-VND-SEC-01", "R-VND-SEC-02", "R-VND-SEC-03"]
    severity: Literal["critical", "high", "medium"]
    legal_ref: str
    explanation: str
    requires_human_review: bool = True
