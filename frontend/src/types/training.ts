export type TrainingScope =
  | "rgpd_lopdgdd"
  | "ciberseguridad_phishing"
  | "ens_iso27001"
  | "eu_ai_act"
  | "canal_etico";

export type TrainingStatus = "valid" | "renewal_due_soon" | "expired";

export interface TrainingSessionCreate {
  title: string;
  target_group: string;
  regulatory_scope: TrainingScope;
  delivered_at_utc: string;
  renewal_period_months: number;
  next_renewal_utc?: string | null;
  attendee_count: number;
  target_headcount: number;
  evidence_reference?: string;
  notes?: string;
}

export interface TrainingSessionUpdate {
  title?: string;
  target_group?: string;
  regulatory_scope?: TrainingScope;
  delivered_at_utc?: string;
  renewal_period_months?: number;
  next_renewal_utc?: string | null;
  attendee_count?: number;
  target_headcount?: number;
  evidence_reference?: string;
  notes?: string;
}

export interface TrainingSessionRecord {
  session_id: string;
  title: string;
  target_group: string;
  regulatory_scope: TrainingScope;
  delivered_at_utc: string;
  renewal_period_months: number;
  next_renewal_utc: string | null;
  attendee_count: number;
  target_headcount: number;
  completion_rate_pct: number;
  evidence_reference: string;
  notes: string;
  updated_at_utc: string;
}

export interface TrainingEvaluation {
  status: TrainingStatus;
  low_completion_warning: boolean;
  triggered_rules: string[];
  days_to_renewal: number | null;
  explanation: string;
  requires_human_review: boolean;
}

export interface TrainingItem {
  session: TrainingSessionRecord;
  evaluation: TrainingEvaluation;
}
