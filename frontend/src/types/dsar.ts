export type DSARRightType =
  | "access"
  | "rectification"
  | "erasure"
  | "restriction"
  | "portability"
  | "objection"
  | "automated_decision";

export type DSARStatus =
  | "received"
  | "identity_check"
  | "in_progress"
  | "extended"
  | "responded"
  | "refused"
  | "closed";

export type IdentityStatus = "not_required" | "pending" | "verified" | "failed";

export type DSARChannel = "email" | "web_form" | "postal" | "in_person";

export type DSARSlaStatus = "on_track" | "due_soon" | "overdue" | "met" | "breached";

export interface DSARRuleAlert {
  rule_triggered: "R-DSAR-01" | "R-DSAR-02" | "R-DSAR-03" | "R-DSAR-04" | "R-DSAR-05";
  severity: "critical" | "high" | "medium";
  legal_ref: string;
  explanation: string;
  requires_human_review: boolean;
}

export interface DSARDeadlineEvaluation {
  base_due_date: string;
  effective_due_date: string;
  days_elapsed: number;
  days_remaining: number | null;
  sla_status: DSARSlaStatus;
  extension_valid: boolean | null;
  legal_basis_note: string;
}

export interface DSAREventRecord {
  event_id: string;
  request_id: string;
  event_at_utc?: string;
  actor: string;
  action: string;
  note: string;
}

export interface DSARRequest {
  request_id: string;
  requester_ref: string;
  right_type: DSARRightType;
  department_assigned: string;
  channel: DSARChannel;
  received_at: string;
  identity_status: IdentityStatus;
  identity_verified_at: string | null;
  status: DSARStatus;
  extended: boolean;
  extension_notified_at: string | null;
  extension_reason: string | null;
  responded_at: string | null;
  refusal_basis: string | null;
  linked_rat_ids: string[];
  lodge_lock_art32_lopdgdd: boolean;
  summary_note: string;
  rules_version: string;
}

export interface EvaluatedDSAR {
  request: DSARRequest;
  evaluation: DSARDeadlineEvaluation;
  alerts: DSARRuleAlert[];
}

export interface DSARDetail extends EvaluatedDSAR {
  events: DSAREventRecord[];
}

export interface DSARDraftResponse {
  request_id: string;
  source: "local_ollama" | "deterministic_fallback";
  draft: string;
  requires_human_review: boolean;
}

export interface DepartmentBottleneckMetric {
  department: string;
  total_requests: number;
  open_requests: number;
  overdue_count: number;
  extended_count: number;
  avg_resolution_days: number | null;
  sla_compliance_pct: number;
  is_bottleneck: boolean;
}

export interface PrivacyOpsExecutiveKPIs {
  generated_on: string;
  rat_total_activities: number;
  rat_critical_findings: number;
  rat_validated_pct: number;
  rat_dpia_required?: number;
  rat_dpia_pending_decisions?: number;
  rat_dpia_art36_required?: number;
  rat_lia_missing_or_failed?: number;
  rat_toms_critical_gaps?: number;
  rat_ai_act_prohibited?: number;
  rat_ai_act_high_risk?: number;
  rat_ai_act_fria_pending?: number;
  shadow_total_scans: number;
  shadow_critical_findings: number;
  shadow_pending_dispositions: number;
  incidents_total_tickets: number;
  incidents_urgent_clocks: number;
  incidents_high_risk: number;
  dsar_total_requests: number;
  dsar_open_requests: number;
  dsar_overdue_count: number;
  dsar_sla_compliance_pct: number;
  dsar_avg_resolution_days: number | null;
  dsar_extension_rate_pct: number;
  vendors_total: number;
  vendors_dpa_gaps: number;
  vendors_critical_signals: number;
  vendors_rat_impacted: number;
  vendors_tia_high_risk?: number;
  vendors_tia_blocked?: number;
  vendors_nis2_security_gaps?: number;
  capa_open_count?: number;
  capa_overdue_count?: number;
  retention_overdue_count?: number;
  training_expired_count?: number;
  training_avg_completion_pct?: number;
  privacy_gate_total?: number;
  privacy_gate_pending?: number;
  privacy_gate_hold?: number;
  opinions_total?: number;
  opinions_risk_assumed_count?: number;
  framework_scores?: {
    framework: string;
    label: string;
    coverage_pct: number;
    covered_count: number;
    partial_count: number;
    gap_count: number;
    applicable_total: number;
  }[];
  department_bottlenecks: DepartmentBottleneckMetric[];
}
