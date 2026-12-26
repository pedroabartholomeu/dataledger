from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field

EVIDENCE_VAULT_RULES_VERSION = "1.0.0"

EvidenceEntityType = Literal[
    "rat",
    "vendors",
    "capa",
    "training",
    "incidents",
    "dpo_opinions",
]

EvidenceIntegrityStatus = Literal["verified", "tampered", "missing"]


class EvidenceVaultItem(BaseModel):
    evidence_id: str
    entity_type: EvidenceEntityType
    entity_id: str
    original_filename: str
    stored_filename: str
    content_type: str
    size_bytes: int
    sha256_hash: str
    uploaded_at_utc: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    uploaded_by: str = "dpo"
    notes: str = ""
    requires_human_review: bool = True


class EvidenceIntegrityResult(BaseModel):
    evidence_id: str
    original_filename: str
    entity_type: EvidenceEntityType
    entity_id: str
    expected_sha256: str
    actual_sha256: str | None = None
    status: EvidenceIntegrityStatus
    checked_at_utc: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
