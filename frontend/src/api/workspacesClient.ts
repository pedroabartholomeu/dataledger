import type {
  MultiWorkspaceOverviewResponse,
  RestoreWorkspaceResponse,
  WorkspaceInfo,
  WorkspaceListResponse,
  WorkspaceTemplateId,
} from "../types/workspaces";
import { API_BASE_URL, ApiError, parseApiErrorDetail } from "./ratClient";

async function parseError(response: Response): Promise<ApiError> {
  let payload: unknown = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }
  const { message, fieldErrors } = parseApiErrorDetail(payload);
  return new ApiError(response.status, message, fieldErrors);
}

export async function listWorkspaces(): Promise<WorkspaceListResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/workspaces`);
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as WorkspaceListResponse;
}

export async function fetchWorkspacesOverview(): Promise<MultiWorkspaceOverviewResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/workspaces/overview`);
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as MultiWorkspaceOverviewResponse;
}

export async function createWorkspace(
  name: string,
  template: WorkspaceTemplateId = "empty",
): Promise<WorkspaceInfo> {
  const response = await fetch(`${API_BASE_URL}/api/v1/workspaces`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, template }),
  });
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as WorkspaceInfo;
}

export async function activateWorkspace(name: string): Promise<WorkspaceListResponse> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/workspaces/${encodeURIComponent(name)}/activate`,
    { method: "POST" },
  );
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as WorkspaceListResponse;
}

export async function downloadWorkspaceBackup(name: string): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/workspaces/${encodeURIComponent(name)}/backup`,
  );
  if (!response.ok) {
    throw await parseError(response);
  }
  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = `dpo_workspace_${name}.db`;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.URL.revokeObjectURL(url);
}

export async function restoreWorkspaceBackup(
  name: string,
  file: File,
): Promise<RestoreWorkspaceResponse> {
  const formData = new FormData();
  formData.append("file", file);
  const response = await fetch(
    `${API_BASE_URL}/api/v1/workspaces/${encodeURIComponent(name)}/restore`,
    {
      method: "POST",
      body: formData,
    },
  );
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as RestoreWorkspaceResponse;
}

export async function shutdownLocalServer(): Promise<{ status: string }> {
  const response = await fetch(`${API_BASE_URL}/api/v1/system/shutdown`, {
    method: "POST",
  });
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as { status: string };
}
