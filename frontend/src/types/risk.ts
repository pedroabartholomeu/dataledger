export type RiskLevel = "low" | "medium" | "high" | "critical";
export type DPIAFullDecision =
  | "pending"
  | "approved"
  | "consultation_aepd_initiated"
  | "rejected";

export interface RiskDimensionScore {
  probability: number;
  impact: number;
}

export interface DPIAFullInput {
  purpose_necessity_justified: boolean;
  data_minimization_verified: boolean;
  retention_proportionate: boolean;
  subject_rights_mechanisms: boolean;
  confidentiality: RiskDimensionScore;
  integrity: RiskDimensionScore;
  rights_freedoms: RiskDimensionScore;
  mitigation_controls: string[];
  consultation_notes: string;
}

export interface DPIAFullResult {
  assessment_id: string;
  activity_id: string;
  rules_version: string;
  evaluated_at_utc: string;
  inherent_score: number;
  inherent_level: RiskLevel;
  residual_score: number;
  residual_level: RiskLevel;
  mitigation_reduction: number;
  prior_consultation_art36_required: boolean;
  triggered_rules: string[];
  explanation: string;
  dpo_decision: DPIAFullDecision;
  dpo_rationale: string | null;
  decided_by: string | null;
  decided_at_utc: string | null;
  input_snapshot: DPIAFullInput;
  requires_human_review: boolean;
}

export type LIAOutcome =
  | "lia_passed"
  | "lia_passed_with_safeguards"
  | "lia_failed_rely_on_other_basis";
export type LIADecision = "pending" | "approved" | "rejected_change_basis";

export interface LIAAssessmentInput {
  legitimate_interest_specific_and_real: boolean;
  interest_description: string;
  strictly_necessary: boolean;
  less_intrusive_alternative_exists: boolean;
  reasonable_expectation_by_subject: boolean;
  involves_vulnerable_or_minors: boolean;
  involves_special_categories: boolean;
  clear_opt_out_mechanism: boolean;
  additional_safeguards_applied: boolean;
  safeguards_notes: string;
}

export interface LIAAssessmentResult {
  lia_id: string;
  activity_id: string;
  basis_is_legitimate_interest: boolean;
  rules_version: string;
  evaluated_at_utc: string;
  outcome: LIAOutcome;
  triggered_rules: string[];
  explanation: string;
  dpo_decision: LIADecision;
  dpo_rationale: string | null;
  decided_by: string | null;
  decided_at_utc: string | null;
  input_snapshot: LIAAssessmentInput;
  requires_human_review: boolean;
}

export type ENSCategory = "no_aplica" | "basico" | "medio" | "alto";

export interface TOMSControlsInput {
  encryption_at_rest: boolean;
  encryption_in_transit: boolean;
  mfa_enforced: boolean;
  least_privilege_rbac: boolean;
  immutable_backups: boolean;
  access_logging: boolean;
  restore_tested: boolean;
  pseudonymization: boolean;
  ens_category_reference: ENSCategory;
  notes: string;
}

export interface TOMSControlsRecord extends TOMSControlsInput {
  activity_id: string;
  updated_at_utc: string;
}

export interface TOMSSignal {
  rule_triggered: "R-TOM-01" | "R-TOM-02" | "R-TOM-03";
  severity: "critical" | "high" | "medium";
  legal_ref: string;
  explanation: string;
  requires_human_review: boolean;
}

export type ENSCertLevel = "none" | "basico" | "medio" | "alto";

export interface VendorSecurityPostureInput {
  iso_27001_certified: boolean;
  ens_certified_level: ENSCertLevel;
  soc2_type2_certified: boolean;
  cert_expiry_utc: string | null;
  supports_sso_mfa: boolean;
  pentest_last_12m: boolean;
  notes: string;
}

export interface VendorSecurityPostureRecord extends VendorSecurityPostureInput {
  vendor_id: string;
  updated_at_utc: string;
}

export interface VendorSecuritySignal {
  rule_triggered: "R-VND-SEC-01" | "R-VND-SEC-02" | "R-VND-SEC-03";
  severity: "critical" | "high" | "medium";
  legal_ref: string;
  explanation: string;
  requires_human_review: boolean;
}
