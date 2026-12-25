import type { VendorSecurityPostureRecord, VendorSecuritySignal } from "./risk";

export type DPAStatus = "signed" | "in_negotiation" | "missing" | "expired";

export type VendorCriticality = "low" | "medium" | "high";

export type VendorRuleId =
  | "R-VND-01"
  | "R-VND-02"
  | "R-VND-03"
  | "R-VND-04"
  | "R-VND-05"
  | "R-VND-06";

export type VendorSeverity = "critical" | "high" | "medium";

export interface SubprocessorItem {
  name: string;
  country: string;
  purpose: string;
}

export interface Art28Checklist {
  documented_instructions: boolean;
  confidentiality_commitment: boolean;
  security_art32: boolean;
  subprocessor_authorization: boolean;
  dsar_and_breach_assistance: boolean;
  breach_notification_hours: number | null;
  deletion_or_return_on_exit: boolean;
  audit_rights: boolean;
}

export interface VendorProcessor {
  id: string;
  name: string;
  service_category: string;
  country: string;
  processing_locations: string[];
  linked_rat_ids: string[];
  dpa_status: DPAStatus;
  dpa_signed_at: string | null;
  dpa_review_cycle_months: number;
  last_assessed_at: string;
  subprocessors: SubprocessorItem[];
  art28_clauses_checklist: Art28Checklist;
  international_transfer: boolean;
  transfer_safeguard: string | null;
  transfer_documentation_ref: string | null;
  criticality: VendorCriticality;
  rules_version: string;
}

export interface VendorAssessmentEvent {
  event_id: string;
  vendor_id: string;
  actor: string;
  created_at_utc?: string;
  event_type: string;
  notes: string;
}

export interface VendorSignal {
  vendor_id: string;
  rule_triggered: VendorRuleId;
  severity: VendorSeverity;
  legal_ref: string;
  explanation: string;
  affected_rat_ids: string[];
  requires_human_review: boolean;
}

export type TransferMechanism =
  | "adequacy_art_45"
  | "eu_us_dpf"
  | "scc_art_46"
  | "bcr_art_47"
  | "derogation_art_49"
  | "none";

export type GovernmentAccessRisk = "low" | "medium" | "high";

export type TIAOutcome =
  | "transfer_allowed_adequate"
  | "transfer_allowed_with_measures"
  | "transfer_high_risk_action_required"
  | "transfer_blocked_unmitigated";

export type TIARuleId = "R-TIA-01" | "R-TIA-02" | "R-TIA-03" | "R-TIA-04";

export type TIADecision = "pending" | "approved" | "suspended";

export interface SupplementaryTechnicalMeasures {
  e2e_encryption_eu_keys: boolean;
  pseudonymization_pre_transfer: boolean;
  split_processing: boolean;
}

export interface SupplementaryContractualMeasures {
  transparency_report_commitment: boolean;
  challenge_unlawful_requests: boolean;
  notify_subject_if_permitted: boolean;
}

export interface TIAAssessmentInput {
  transfer_mechanism: TransferMechanism;
  eu_us_dpf_certified: boolean;
  government_access_risk: GovernmentAccessRisk;
  supplementary_technical_measures: SupplementaryTechnicalMeasures;
  supplementary_contractual_measures: SupplementaryContractualMeasures;
  notes: string;
}

export interface TIAAssessmentResult {
  tia_id: string;
  vendor_id: string;
  rules_version: string;
  evaluated_at_utc: string;
  input_snapshot: TIAAssessmentInput;
  non_eea_countries: string[];
  adequate_countries: string[];
  non_adequate_countries: string[];
  inherited_sensitive_rat_ids: string[];
  outcome: TIAOutcome;
  triggered_rules: TIARuleId[];
  explanation: string;
  dpo_decision: TIADecision;
  dpo_rationale: string | null;
  decided_by: string | null;
  decided_at_utc: string | null;
  requires_human_review: boolean;
}

export interface TIADecisionRequest {
  dpo_decision: TIADecision;
  dpo_rationale: string;
  decided_by?: string;
}

export interface EvaluatedVendor {
  vendor: VendorProcessor;
  signals_count: number;
  signals: VendorSignal[];
  latest_tia?: TIAAssessmentResult | null;
  security_posture?: VendorSecurityPostureRecord | null;
  security_signals?: VendorSecuritySignal[];
}

export interface VendorAuditDetail extends EvaluatedVendor {
  events: VendorAssessmentEvent[];
  tia_assessments?: TIAAssessmentResult[];
}
