import type { AuditEnvelope, ExportFormat } from "../types/rat";
import type {
  DSARDetail,
  DSARDraftResponse,
  DSAREventRecord,
  DSARRequest,
  EvaluatedDSAR,
  PrivacyOpsExecutiveKPIs,
} from "../types/dsar";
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

function triggerDownload(blob: Blob, filename: string): void {
  const url = window.URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.URL.revokeObjectURL(url);
}

export async function getPrivacyOpsAnalytics(): Promise<AuditEnvelope<PrivacyOpsExecutiveKPIs>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/dsar/analytics`);
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as AuditEnvelope<PrivacyOpsExecutiveKPIs>;
}

export async function downloadAnalyticsExport(format: ExportFormat): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/v1/dsar/analytics/export?format=${format}`);
  if (!response.ok) {
    throw await parseError(response);
  }
  const ext = format === "markdown" ? "md" : format;
  triggerDownload(await response.blob(), `privacy_ops_analytics.${ext}`);
}

export async function listDsarRequests(): Promise<AuditEnvelope<EvaluatedDSAR[]>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/dsar/requests`);
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as AuditEnvelope<EvaluatedDSAR[]>;
}

export async function getDsarDetail(requestId: string): Promise<AuditEnvelope<DSARDetail>> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/dsar/requests/${encodeURIComponent(requestId)}`,
  );
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as AuditEnvelope<DSARDetail>;
}

export async function upsertDsarRequest(
  request: DSARRequest,
): Promise<{ status: string } & EvaluatedDSAR> {
  const response = await fetch(`${API_BASE_URL}/api/v1/dsar/requests`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as { status: string } & EvaluatedDSAR;
}

export async function deleteDsarRequest(
  requestId: string,
): Promise<{ status: string; request_id: string }> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/dsar/requests/${encodeURIComponent(requestId)}`,
    { method: "DELETE" },
  );
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as { status: string; request_id: string };
}

export async function addDsarEvent(
  requestId: string,
  event: DSAREventRecord,
): Promise<{ status: string; event: DSAREventRecord }> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/dsar/requests/${encodeURIComponent(requestId)}/events`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(event),
    },
  );
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as { status: string; event: DSAREventRecord };
}

export async function generateDsarDraft(requestId: string): Promise<DSARDraftResponse> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/dsar/requests/${encodeURIComponent(requestId)}/draft-response`,
    { method: "POST" },
  );
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as DSARDraftResponse;
}

export async function downloadDsarExport(requestId: string, format: ExportFormat): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/dsar/requests/${encodeURIComponent(requestId)}/export?format=${format}`,
  );
  if (!response.ok) {
    throw await parseError(response);
  }
  const ext = format === "markdown" ? "md" : format;
  triggerDownload(await response.blob(), `dsar_${requestId}.${ext}`);
}
