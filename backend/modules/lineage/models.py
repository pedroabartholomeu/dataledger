from typing import Any, Literal

from pydantic import BaseModel, Field

LineageNodeType = Literal["rat", "vendor", "subprocessor", "country"]
LineageRiskLevel = Literal["low", "medium", "high", "critical"]
CountryTier = Literal["eea", "adequate_or_dpf", "non_adequate_third_country"]
LineageRelation = Literal["uses_processor", "delegates_subprocessor", "processes_in_country"]


class LineageNode(BaseModel):
    id: str = Field(..., min_length=1)
    column: Literal[1, 2, 3, 4]
    node_type: LineageNodeType
    label: str
    subtitle: str = ""
    risk_level: LineageRiskLevel = "low"
    alerts: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class LineageEdge(BaseModel):
    id: str = Field(..., min_length=1)
    source: str = Field(..., min_length=1)
    target: str = Field(..., min_length=1)
    relation: LineageRelation
    is_international_transfer: bool = False
    risk_level: LineageRiskLevel = "low"


class LineageSummary(BaseModel):
    rat_count: int
    vendor_count: int
    subprocessor_count: int
    country_count: int
    total_edges: int
    international_transfer_edges: int
    alert_nodes_count: int
    alert_flows_count: int


class LineageGraph(BaseModel):
    rules_version: str = "1.0.0"
    nodes: list[LineageNode]
    edges: list[LineageEdge]
    summary: LineageSummary
    requires_human_review: bool = True
