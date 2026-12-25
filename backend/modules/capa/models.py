from typing import Literal

from pydantic import BaseModel, Field

CAPASourceModule = Literal[
    "rat",
    "dpia",
    "lia",
    "toms",
    "ai_act",
    "vendors",
    "tia",
    "nis2",
    "incidents",
    "dsar",
    "retention",
    "training",
    "privacy_gate",
    "crosswalk",
    "manual",
]
CAPASeverity = Literal["low", "medium", "high", "critical"]
CAPAStatus = Literal["open", "in_progress", "verified_closed"]


class CAPAAction(BaseModel):
    capa_id: str
    title: str
    description: str = ""
    source_module: CAPASourceModule
    source_entity_id: str
    severity: CAPASeverity
    status: CAPAStatus
    owner_role: str
    due_date_utc: str | None = None
    evidence_note: str = ""
    created_at_utc: str
    updated_at_utc: str
    closed_at_utc: str | None = None


class CAPAActionCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=160)
    description: str = Field(default="", max_length=2000)
    source_module: CAPASourceModule = "manual"
    source_entity_id: str = Field(default="MANUAL", min_length=1, max_length=80)
    severity: CAPASeverity = "medium"
    owner_role: str = Field(default="DPO", min_length=2, max_length=60)
    due_date_utc: str | None = None
    evidence_note: str = Field(default="", max_length=2000)


class CAPAActionUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    severity: CAPASeverity | None = None
    status: CAPAStatus | None = None
    owner_role: str | None = Field(default=None, min_length=2, max_length=60)
    due_date_utc: str | None = None
    evidence_note: str | None = Field(default=None, max_length=2000)


class CAPASuggestion(BaseModel):
    title: str
    description: str
    source_module: CAPASourceModule
    source_entity_id: str
    severity: CAPASeverity
    owner_role: str
    reason_code: str
    requires_human_review: bool = True
