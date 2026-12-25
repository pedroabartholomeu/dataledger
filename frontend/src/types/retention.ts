export type PrescriptionBasis =
  | "fiscal_4y"
  | "civil_5y"
  | "mercantil_6y"
  | "laboral_4y"
  | "administrativo_3y"
  | "custom";

export type LifecycleState = "active" | "blocked_art32" | "suppressed_archived";
export type RetentionCertType = "block_art32" | "definitive_deletion";
export type RetentionAlertStatus =
  | "on_track"
  | "block_due_soon"
  | "block_overdue"
  | "deletion_due_soon"
  | "deletion_overdue";

export interface RetentionScheduleInput {
  active_period_label: string;
  next_block_review_utc: string | null;
  prescription_basis: PrescriptionBasis;
  prescription_years: number;
  scheduled_deletion_utc: string | null;
  lifecycle_state: LifecycleState;
  custodian_role: string;
  notes: string;
}

export interface RetentionScheduleRecord extends RetentionScheduleInput {
  activity_id: string;
  updated_at_utc: string;
}

export interface RetentionEvaluation {
  alert_status: RetentionAlertStatus;
  rule_triggered: "R-RET-01" | "R-RET-02" | "R-RET-03" | "R-RET-04" | null;
  severity: "ok" | "medium" | "critical";
  days_to_milestone: number | null;
  explanation: string;
  requires_human_review: boolean;
}

export interface RetentionCertificateCreate {
  cert_type: RetentionCertType;
  executed_by_role: string;
  technical_method: string;
  scope_summary: string;
  notes?: string;
}

export interface RetentionCertificate extends RetentionCertificateCreate {
  cert_id: string;
  activity_id: string;
  executed_at_utc: string;
}

export interface RetentionScheduleItem {
  activity_id: string;
  activity_name: string;
  department: string;
  retention_period: string;
  schedule: RetentionScheduleRecord | null;
  evaluation: RetentionEvaluation | null;
  certificates_count: number;
  latest_certificate: RetentionCertificate | null;
}
