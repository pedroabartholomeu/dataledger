export type LegalBasisArt6 =
  | "art_6_1_a"
  | "art_6_1_b"
  | "art_6_1_c"
  | "art_6_1_d"
  | "art_6_1_e"
  | "art_6_1_f";

export interface PurposeLegalBasis {
  purpose: string;
  legal_basis_code: LegalBasisArt6;
  legal_basis_detail?: string | null;
}

export type ControlStatus = "implemented" | "partial" | "planned" | "not_applicable";

export interface ControlAssessment {
  control_id: string;
  status: ControlStatus;
  justification?: string | null;
  evidence_ref?: string | null;
}

export type ReviewDecision = "approved" | "risk_accepted" | "remediation_required";

export interface DPOReviewRecord {
  review_id: string;
  activity_id: string;
  reviewer: string;
  reviewed_at_utc?: string;
  rules_version: string;
  decision: ReviewDecision;
  rationale: string;
  covered_signal_ids: string[];
}

export interface TreatmentActivity {
  id: string;
  name: string;
  department: string;
  controller_name: string;
  controller_contact: string;
  dpo_contact?: string | null;
  purpose_bases: PurposeLegalBasis[];
  purpose: string;
  legal_basis: string;
  special_category_basis?: string | null;
  data_subjects: string[];
  data_categories: string[];
  recipients: string[];
  has_special_categories: boolean;
  involves_minors: boolean;
  involves_financial_data: boolean;
  international_transfers: boolean;
  transfer_destinations: string[];
  transfer_mechanism?: string | null;
  retention_period: string;
  review_cycle_months: number;
  last_reviewed_at: string;
  implemented_controls: string[];
  control_assessments: ControlAssessment[];
  dpo_validated: boolean;
  validated_by?: string | null;
  validated_at?: string | null;
}

export type FindingSeverity = "critical" | "high" | "medium";

export interface ControlGapFinding {
  treatment_id: string;
  rule_triggered: string;
  severity: FindingSeverity;
  control_id?: string | null;
  legal_ref: string;
  explanation: string;
  requires_human_review: boolean;
}

export interface TechnicalControl {
  id: string;
  name: string;
  category: string;
  gdpr_ref: string;
  iso27001_ref: string;
  ens_ref: string;
}

export interface AuditEnvelope<T> {
  exported_at_utc: string;
  module: string;
  rules_version: string;
  deterministic_engine: boolean;
  data: T;
}

export interface EvaluatedActivity {
  activity: TreatmentActivity;
  findings_count: number;
  findings: ControlGapFinding[];
}

export interface ActivityAuditDetail {
  activity: TreatmentActivity;
  findings: ControlGapFinding[];
  reviews: DPOReviewRecord[];
}

export interface HealthResponse {
  status: string;
  app: string;
  active_workspace?: string;
  demo_mode: boolean;
  telemetry_enabled: boolean;
}

export interface UpsertResponse {
  status: string;
  activity_id: string;
  findings: ControlGapFinding[];
}

export type ExportFormat = "csv" | "markdown" | "json";
