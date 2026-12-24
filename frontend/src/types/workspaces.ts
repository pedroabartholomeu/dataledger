export interface WorkspaceInfo {
  name: string;
  is_demo: boolean;
  is_active: boolean;
  size_bytes: number;
  updated_at_utc: string;
}

export interface WorkspaceListResponse {
  active_workspace: string;
  workspaces: WorkspaceInfo[];
}

export interface RestoreWorkspaceResponse {
  status: string;
  workspace: WorkspaceInfo;
}
