export type SnapshotSourceType = "dossier_zip" | "annual_report";

export interface AuditSnapshotRecord {
  snapshot_id: string;
  source_type: SnapshotSourceType;
  created_at_utc: string;
  ledger_head_hash: string;
  metrics: Record<string, unknown>;
}

export interface AuditSnapshotDiff {
  baseline_snapshot_id: string;
  baseline_source_type: SnapshotSourceType;
  baseline_created_at_utc: string;
  baseline_ledger_head_hash: string;
  current_ledger_head_hash: string;
  compared_at_utc: string;
  rat_added_ids: string[];
  rat_removed_ids: string[];
  rat_delta: number;
  vendors_regularized_delta: number;
  capa_closed_delta: number;
  crosswalk_gaps_delta: number;
  crosswalk_score_delta: number;
  opinions_risk_assumed_delta: number;
  evidences_delta: number;
  baseline_metrics: Record<string, unknown>;
  current_metrics: Record<string, unknown>;
  requires_human_review: boolean;
}
