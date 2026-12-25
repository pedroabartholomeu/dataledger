export type LineageNodeType = "rat" | "vendor" | "subprocessor" | "country";
export type LineageRiskLevel = "low" | "medium" | "high" | "critical";
export type CountryTier = "eea" | "adequate_or_dpf" | "non_adequate_third_country";
export type LineageRelation = "uses_processor" | "delegates_subprocessor" | "processes_in_country";
export type LineageFilterMode = "all" | "alerts" | "non_eea" | "ai_dpia";

export interface LineageNode {
  id: string;
  column: 1 | 2 | 3 | 4;
  node_type: LineageNodeType;
  label: string;
  subtitle: string;
  risk_level: LineageRiskLevel;
  alerts: string[];
  metadata: Record<string, unknown>;
}

export interface LineageEdge {
  id: string;
  source: string;
  target: string;
  relation: LineageRelation;
  is_international_transfer: boolean;
  risk_level: LineageRiskLevel;
}

export interface LineageSummary {
  rat_count: number;
  vendor_count: number;
  subprocessor_count: number;
  country_count: number;
  total_edges: number;
  international_transfer_edges: intOrNumber;
  alert_nodes_count: number;
  alert_flows_count: number;
}

type intOrNumber = number;

export interface LineageGraph {
  rules_version: string;
  nodes: LineageNode[];
  edges: LineageEdge[];
  summary: LineageSummary;
  requires_human_review: boolean;
}
