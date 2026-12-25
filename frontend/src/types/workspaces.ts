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
