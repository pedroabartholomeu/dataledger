from typing import Literal

from pydantic import BaseModel, Field

FrameworkId = Literal["RGPD", "LOPDGDD", "NIS2", "ENS", "EU_AI_ACT"]
ControlStatus = Literal["covered", "partial", "gap", "not_applicable"]
CAPASeverity = Literal["low", "medium", "high", "critical"]


class FrameworkMapping(BaseModel):
    framework: FrameworkId
    reference: str


class CrosswalkControlResult(BaseModel):
    control_id: str
    domain: str
    title: str
    status: ControlStatus
    coverage_pct: float
    evidence_count: int
    open_gaps_summary: str
    mapped_frameworks: list[FrameworkMapping] = Field(default_factory=list)
    target_route: str
    can_create_capa: bool
    suggested_capa_title: str = ""
    suggested_capa_severity: CAPASeverity = "medium"


class FrameworkScoreSummary(BaseModel):
    framework: FrameworkId
    label: str
    coverage_pct: float
    covered_count: int
    partial_count: int
    gap_count: int
    not_applicable_count: int
    applicable_total: int


class CrosswalkMatrixResult(BaseModel):
    rules_version: str
    evaluated_at_utc: str
    overall_coverage_pct: float
    framework_scores: list[FrameworkScoreSummary] = Field(default_factory=list)
    controls: list[CrosswalkControlResult] = Field(default_factory=list)
    requires_human_review: bool = True
