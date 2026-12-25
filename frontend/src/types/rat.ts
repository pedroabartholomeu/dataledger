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

export type DPIAOutcome = "dpia_required" | "dpia_recommended" | "dpia_not_required";
export type DPIADecision = "pending" | "confirmed_required" | "exempted_with_rationale";

export interface DPIAScreeningInput {
  evaluation_or_scoring: boolean;
  automated_decision_legal_effect: boolean;
  systematic_monitoring: boolean;
  large_scale: boolean;
  dataset_matching_or_combining: boolean;
  vulnerable_subjects: boolean;
  innovative_tech_or_ai: boolean;
  prevents_right_or_service: boolean;
  biometric_or_genetic_identification: boolean;
  geolocation_tracking: boolean;
  justification_notes: string;
}

export interface DPIAMatchedCriterion {
  code: string;
  label: string;
  source: "rat_inherited" | "screening_input" | "aepd_mandatory";
  explanation: string;
}

export interface DPIAScreeningResult {
  screening_id: string;
  activity_id: string;
  rules_version: string;
  evaluated_at_utc: string;
  input_snapshot: DPIAScreeningInput;
  inherited_rat_signals: string[];
  matched_criteria: DPIAMatchedCriterion[];
  criteria_count: number;
  mandatory_aepd_trigger: boolean;
  rule_triggered: "R-DPIA-01" | "R-DPIA-02" | "R-DPIA-03";
  outcome: DPIAOutcome;
  dpo_decision: DPIADecision;
  dpo_rationale: string | null;
  decided_by: string | null;
  decided_at_utc: string | null;
  requires_human_review: boolean;
}

export interface DPIADecisionRequest {
  dpo_decision: DPIADecision;
  dpo_rationale: string;
  decided_by: string;
}

export interface EvaluatedActivity {
  activity: TreatmentActivity;
  findings_count: number;
  findings: ControlGapFinding[];
  latest_dpia_screening?: DPIAScreeningResult | null;
}

export interface ActivityAuditDetail {
  activity: TreatmentActivity;
  findings: ControlGapFinding[];
  reviews: DPOReviewRecord[];
  dpia_screenings?: DPIAScreeningResult[];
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

export type ExportFormat = "csv" | "markdown" | "json" | "pdf";
