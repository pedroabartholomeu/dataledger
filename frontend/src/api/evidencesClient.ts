import type {
  EvidenceBulkVerifyResponse,
  EvidenceEntityType,
  EvidenceIntegrityResult,
  EvidenceVaultItem,
} from "../types/evidences";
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

export async function listEvidences(
  entityType?: EvidenceEntityType,
  entityId?: string,
): Promise<EvidenceVaultItem[]> {
  const params = new URLSearchParams();
  if (entityType) params.set("entity_type", entityType);
  if (entityId) params.set("entity_id", entityId);
  const qs = params.toString();
  const response = await fetch(`${API_BASE_URL}/api/v1/evidences${qs ? `?${qs}` : ""}`);
  if (!response.ok) {
    throw await parseError(response);
  }
  const body = (await response.json()) as { items: EvidenceVaultItem[] };
  return body.items;
}

export async function uploadEvidence(
  file: File,
  entityType: EvidenceEntityType,
  entityId: string,
  notes = "",
): Promise<EvidenceVaultItem> {
  const form = new FormData();
  form.append("file", file);
  form.append("entity_type", entityType);
  form.append("entity_id", entityId);
  form.append("notes", notes);
  const response = await fetch(`${API_BASE_URL}/api/v1/evidences/upload`, {
    method: "POST",
    body: form,
  });
  if (!response.ok) {
    throw await parseError(response);
  }
  const body = (await response.json()) as { data: EvidenceVaultItem };
  return body.data;
}

export async function downloadEvidenceFile(item: EvidenceVaultItem): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/evidences/${encodeURIComponent(item.evidence_id)}/download`,
  );
  if (!response.ok) {
    throw await parseError(response);
  }
  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = item.original_filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}

export async function verifySingleEvidence(evidenceId: string): Promise<EvidenceIntegrityResult> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/evidences/${encodeURIComponent(evidenceId)}/verify`,
  );
  if (!response.ok) {
    throw await parseError(response);
  }
  const body = (await response.json()) as { data: EvidenceIntegrityResult };
  return body.data;
}

export async function verifyAllEvidences(): Promise<EvidenceBulkVerifyResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/evidences/verify-all`, {
    method: "POST",
  });
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as EvidenceBulkVerifyResponse;
}

export async function deleteEvidence(evidenceId: string): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/evidences/${encodeURIComponent(evidenceId)}`,
    { method: "DELETE" },
  );
  if (!response.ok) {
    throw await parseError(response);
  }
}
