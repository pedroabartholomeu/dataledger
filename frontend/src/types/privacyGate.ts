export type LegalBasisCandidate =
  | "contract"
  | "legal_obligation"
  | "consent"
  | "legitimate_interest"
  | "public_interest";

export type GateVerdict =
  | "fast_track_low_risk"
  | "conditional_approval_controls_required"
  | "hold_mandatory_assessments_before_launch";

export type GateDecision =
  | "pending"
  | "approved_to_launch"
  | "blocked_pending_remediation";

export interface GateObligationItem {
  code: string;
  title: string;
  legal_ref: string;
  blocking: boolean;
  target_route: string;
  rationale: string;
}

export interface PrivacyGateInput {
  project_name: string;
  business_area: string;
  summary: string;
  target_launch_utc?: string | null;
  processes_personal_data: boolean;
  involves_special_categories_or_minors: boolean;
  legal_basis_candidate: LegalBasisCandidate;
  uses_external_vendor_or_saas: boolean;
  vendor_name_candidate: string;
  vendor_country_code: string;
  involves_profiling_or_large_scale_monitoring: boolean;
  uses_ai_or_automated_decisions: boolean;
  long_term_data_retention: boolean;
  handles_critical_operational_service: boolean;
}

export interface ProvisionedEntities {
  rat_activity_id: string | null;
  vendor_id: string | null;
  retention_activity_id: string | null;
  capa_ids: string[];
  provisioned_at_utc: string | null;
  already_provisioned: boolean;
}

export interface PrivacyGateAssessment {
  gate_id: string;
  input_snapshot: PrivacyGateInput;
  rules_version: string;
  evaluated_at_utc: string;
  gate_verdict: GateVerdict;
  required_obligations: GateObligationItem[];
  triggered_rules: string[];
  dpo_decision: GateDecision;
  dpo_rationale: string;
  decided_at_utc: string | null;
  provisioned_entities: ProvisionedEntities | null;
  requires_human_review: boolean;
}

export interface PrivacyGateListPayload {
  items: PrivacyGateAssessment[];
  total: number;
  pending_count: number;
  hold_count: number;
}
