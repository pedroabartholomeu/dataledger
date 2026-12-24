from datetime import UTC, datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class PIIType(str, Enum):
    DNI = "dni"
    NIE = "nie"
    IBAN = "iban"
    EMAIL = "email"
    PHONE_ES = "phone_es"
    FULL_NAME = "full_name"
    BIRTH_DATE = "birth_date"
    IP_ADDRESS = "ip_address"
    HEALTH_INDICATOR = "health_indicator"
    MINOR_INDICATOR = "minor_indicator"
    FINANCIAL_INDICATOR = "financial_indicator"
    CREDENTIALS = "credentials"
    QUASI_IDENTIFIER = "quasi_identifier"


class ColumnFinding(BaseModel):
    column_name: str
    sheet_name: str
    detected_pii_types: list[PIIType]
    inferred_rat_category: str
    detection_method: Literal["header_keyword", "value_pattern", "both"]
    match_ratio: float = Field(..., ge=0.0, le=1.0)
    sample_hits_count: int = Field(..., ge=0)
    is_special_category_art9: bool = False
    confidence: Literal["high", "medium"]


class ShadowDataFinding(BaseModel):
    finding_id: str
    scan_id: str
    rule_triggered: Literal[
        "R-SHD-01",
        "R-SHD-02",
        "R-SHD-03",
        "R-SHD-04",
        "R-SHD-05",
        "R-SHD-06",
    ]
    severity: Literal["critical", "high", "medium"]
    column_name: str | None = None
    inferred_category: str
    legal_ref: str
    explanation: str
    candidate_rat_ids: list[str] = Field(default_factory=list)
    requires_human_review: bool = True


DispositionStatus = Literal[
    "pending",
    "confirmed_shadow_data",
    "mapped_to_rat",
    "false_positive",
]


class DPODispositionRequest(BaseModel):
    dpo_disposition: Literal["confirmed_shadow_data", "mapped_to_rat", "false_positive"]
    reviewed_by: str = Field(..., min_length=2)
    review_note: str = Field(..., min_length=10)


class ShadowDataScanRecord(BaseModel):
    scan_id: str
    scanned_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))
    filename_sanitized: str
    file_format: Literal["csv", "xlsx"]
    file_size_bytes: int = Field(..., ge=1)
    file_sha256: str = Field(..., min_length=64, max_length=64)
    department_declared: str | None = None
    linked_rat_id: str | None = None
    rows_sampled: int = Field(..., ge=0)
    columns_analyzed: int = Field(..., ge=0)
    rules_version: str
    column_findings: list[ColumnFinding] = Field(default_factory=list)
    shadow_findings: list[ShadowDataFinding] = Field(default_factory=list)
    dpo_disposition: DispositionStatus = "pending"
    reviewed_by: str | None = None
    review_note: str | None = None
