export type WorkspaceTemplateId = "empty" | "spain_sme_baseline";

export interface WorkspaceSeedCounts {
  rat_activities: number;
  vendors: number;
}

export interface WorkspaceInfo {
  name: string;
  is_demo: boolean;
  is_active: boolean;
  size_bytes: number;
  updated_at_utc: string;
  template?: WorkspaceTemplateId;
  seeded_counts?: WorkspaceSeedCounts;
}

export interface WorkspaceListResponse {
  active_workspace: string;
  workspaces: WorkspaceInfo[];
}

export interface RestoreWorkspaceResponse {
  status: string;
  workspace: WorkspaceInfo;
}

export interface WorkspaceAlertsBreakdown {
  dsar_overdue: number;
  incidents_urgent: number;
  vendors_dpa_critical: number;
  retention_overdue: number;
  opinions_risk_assumed: number;
}

export interface WorkspaceOverviewRow {
  name: string;
  is_demo: boolean;
  is_active: boolean;
  size_bytes: number;
  updated_at_utc: string;
  overall_compliance_pct: number;
  critical_alerts_count: number;
  alerts_breakdown: WorkspaceAlertsBreakdown;
  ledger_status: "valid" | "tampered" | "empty";
  ledger_events_count: number;
  last_dossier_exported_at_utc: string | null;
  rat_count: number;
  vendors_count: number;
}

export interface MultiWorkspaceOverviewResponse {
  rules_version: string;
  active_workspace: string;
  total_workspaces: number;
  client_workspaces_count: number;
  total_critical_alerts: number;
  avg_client_compliance_pct: number;
  workspaces: WorkspaceOverviewRow[];
  requires_human_review: boolean;
}
