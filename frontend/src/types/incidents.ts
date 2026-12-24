export interface CIABreachImpact {
  confidentiality: boolean;
  integrity: boolean;
  availability: boolean;
  encryption_at_rest_intact: boolean;
  backup_recovery_verified: boolean;
}

export type RiskLevel = "low" | "medium" | "high" | "very_high";

export interface ENISARiskBreakdown {
  dpc_score: number;
  ei_score: number;
  cb_score: number;
  total_score: number;
  risk_level: RiskLevel;
  factor_explanations: string[];
  methodology_ref: string;
}

export type DeadlineStatus =
  | "not_applicable"
  | "pending_awareness"
  | "active"
  | "due_soon"
  | "overdue"
  | "submitted"
  | "exempted";

export interface RegulatoryDeadline {
  clock_id: "NIS2-24H" | "NIS2-72H" | "RGPD-72H" | "RGPD-ART34" | "RGPD-ART33-5";
  regime: "NIS2" | "RGPD";
  obligation_name: string;
  applies: boolean;
  applicability_reason: string;
  trigger_event: string;
  trigger_timestamp_utc?: string | null;
  due_at_utc?: string | null;
  remaining_hours?: number | null;
  status: DeadlineStatus;
  extension_or_exception_note?: string | null;
  requires_human_validation: boolean;
}

export interface RATControlCrossCheck {
  rat_id: string;
  rat_found: boolean;
  rat_name?: string | null;
  missing_controls: string[];
  triggered_rat_rules: string[];
  note: string;
}

export type DecisionRole = "DPO" | "CISO" | "Joint_SOC_DPO";

export interface IncidentDecisionRecord {
  decision_id: string;
  incident_id: string;
  decided_at_utc?: string;
  decided_by: string;
  role: DecisionRole;
  notify_aepd: boolean;
  notify_csirt_nis2: boolean;
  notify_data_subjects: boolean;
  phased_delivery_art33_4: boolean;
  rationale: string;
  rules_version: string;
}

export type ContainmentStatus = "investigating" | "contained" | "eradicated" | "closed";

export interface SecurityIncidentTicket {
  incident_id: string;
  title: string;
  source_system: string;
  detected_at_utc: string;
  controller_awareness_at_utc?: string | null;
  nis2_significant_awareness_at_utc?: string | null;
  entity_in_nis2_scope: boolean;
  is_significant_service_disruption: boolean;
  affects_personal_data: boolean;
  linked_rat_ids: string[];
  affected_data_categories: string[];
  has_special_categories_art9: boolean;
  involves_minors: boolean;
  involves_financial_data: boolean;
  estimated_affected_subjects: number;
  cia_impact: CIABreachImpact;
  malicious_intent: boolean;
  containment_status: ContainmentStatus;
  technical_summary: string;
  rules_version: string;
}

export interface EvaluatedIncident {
  ticket: SecurityIncidentTicket;
  risk_breakdown: ENISARiskBreakdown;
  deadlines: RegulatoryDeadline[];
  rat_cross_checks: RATControlCrossCheck[];
}

export interface IncidentDetail extends EvaluatedIncident {
  decisions: IncidentDecisionRecord[];
}

export interface DraftSummaryResponse {
  incident_id: string;
  source: "local_ollama" | "deterministic_fallback";
  draft: string;
  requires_human_review: boolean;
}
