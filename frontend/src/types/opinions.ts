export type OpinionRiskLevel = "low" | "medium" | "high" | "critical";

export type ManagementDecisionStatus =
  | "pending"
  | "accepted"
  | "partially_accepted"
  | "rejected_risk_assumed";

export interface DPOOpinion {
  opinion_id: string;
  opinion_date: string;
  requesting_department: string;
  subject: string;
  linked_rat_ids: string[];
  linked_vendor_ids: string[];
  risk_level: OpinionRiskLevel;
  dpo_recommendation: string;
  legal_reference: string;
  management_decision: ManagementDecisionStatus;
  management_decision_date: string | null;
  management_rationale: string;
  created_at_utc: string;
  updated_at_utc: string;
  is_high_risk_assumed: boolean;
  requires_human_review: boolean;
}

export interface DPOOpinionCreate {
  opinion_date: string;
  requesting_department: string;
  subject: string;
  linked_rat_ids: string[];
  linked_vendor_ids: string[];
  risk_level: OpinionRiskLevel;
  dpo_recommendation: string;
  legal_reference: string;
}

export interface DPOOpinionDecisionUpdate {
  management_decision: ManagementDecisionStatus;
  management_decision_date: string | null;
  management_rationale: string;
}

export interface DPOOpinionListResponse {
  rules_version: string;
  count: number;
  high_risk_assumed_count: number;
  items: DPOOpinion[];
}
