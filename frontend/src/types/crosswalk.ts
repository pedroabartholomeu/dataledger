export type FrameworkId = "RGPD" | "LOPDGDD" | "NIS2" | "ENS" | "EU_AI_ACT";
export type ControlStatus = "covered" | "partial" | "gap" | "not_applicable";

export interface FrameworkMapping {
  framework: FrameworkId;
  reference: string;
}

export interface CrosswalkControlResult {
  control_id: string;
  domain: string;
  title: string;
  status: ControlStatus;
  coverage_pct: number;
  evidence_count: number;
  open_gaps_summary: string;
  mapped_frameworks: FrameworkMapping[];
  target_route: string;
  can_create_capa: boolean;
  suggested_capa_title: string;
  suggested_capa_severity: "low" | "medium" | "high" | "critical";
}

export interface FrameworkScoreSummary {
  framework: FrameworkId;
  label: string;
  coverage_pct: number;
  covered_count: number;
  partial_count: number;
  gap_count: number;
  not_applicable_count: number;
  applicable_total: number;
}

export interface CrosswalkMatrixResult {
  rules_version: string;
  evaluated_at_utc: string;
  overall_coverage_pct: number;
  framework_scores: FrameworkScoreSummary[];
  controls: CrosswalkControlResult[];
  requires_human_review: boolean;
}
