export type CAPASourceModule =
  | "rat"
  | "dpia"
  | "lia"
  | "toms"
  | "ai_act"
  | "vendors"
  | "tia"
  | "nis2"
  | "incidents"
  | "dsar"
  | "retention"
  | "training"
  | "privacy_gate"
  | "crosswalk"
  | "manual";

export type CAPASeverity = "low" | "medium" | "high" | "critical";
export type CAPAStatus = "open" | "in_progress" | "verified_closed";

export interface CAPAAction {
  capa_id: string;
  title: string;
  description: string;
  source_module: CAPASourceModule;
  source_entity_id: string;
  severity: CAPASeverity;
  status: CAPAStatus;
  owner_role: string;
  due_date_utc: string | null;
  evidence_note: string;
  created_at_utc: string;
  updated_at_utc: string;
  closed_at_utc: string | null;
}

export interface CAPAActionCreate {
  title: string;
  description?: string;
  source_module: CAPASourceModule;
  source_entity_id: string;
  severity: CAPASeverity;
  owner_role: string;
  due_date_utc?: string | null;
  evidence_note?: string;
}

export interface CAPAActionUpdate {
  title?: string;
  description?: string;
  severity?: CAPASeverity;
  status?: CAPAStatus;
  owner_role?: string;
  due_date_utc?: string | null;
  evidence_note?: string;
}

export interface CAPASuggestion {
  title: string;
  description: string;
  source_module: CAPASourceModule;
  source_entity_id: string;
  severity: CAPASeverity;
  owner_role: string;
  reason_code: string;
  requires_human_review: boolean;
}
