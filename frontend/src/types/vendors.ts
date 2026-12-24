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

export interface EvaluatedVendor {
  vendor: VendorProcessor;
  signals_count: number;
  signals: VendorSignal[];
}

export interface VendorAuditDetail extends EvaluatedVendor {
  events: VendorAssessmentEvent[];
}
