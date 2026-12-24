import type { AuditEnvelope, ExportFormat } from "../types/rat";
import type { DPODispositionRequest, ShadowDataScanRecord } from "../types/shadow";
import { API_BASE_URL, ApiError, parseApiErrorDetail } from "./ratClient";

async function parseErrorResponse(response: Response): Promise<ApiError> {
  let payload: unknown = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }
  const { message, fieldErrors } = parseApiErrorDetail(payload);
  return new ApiError(response.status, message, fieldErrors);
}

export async function scanFile(
  file: File,
  options?: { departmentDeclared?: string; linkedRatId?: string },
): Promise<ShadowDataScanRecord> {
  const formData = new FormData();
  formData.append("file", file);
  if (options?.departmentDeclared?.trim()) {
    formData.append("department_declared", options.departmentDeclared.trim());
  }
  if (options?.linkedRatId?.trim()) {
    formData.append("linked_rat_id", options.linkedRatId.trim());
  }

  const response = await fetch(`${API_BASE_URL}/api/v1/shadow-data/scan`, {
    method: "POST",
    body: formData,
  });
  if (!response.ok) {
    throw await parseErrorResponse(response);
  }
  return (await response.json()) as ShadowDataScanRecord;
}

export async function listScans(): Promise<AuditEnvelope<ShadowDataScanRecord[]>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/shadow-data/scans`);
  if (!response.ok) {
    throw await parseErrorResponse(response);
  }
  return (await response.json()) as AuditEnvelope<ShadowDataScanRecord[]>;
}

export async function getScanDetail(scanId: string): Promise<AuditEnvelope<ShadowDataScanRecord>> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/shadow-data/scans/${encodeURIComponent(scanId)}`,
  );
  if (!response.ok) {
    throw await parseErrorResponse(response);
  }
  return (await response.json()) as AuditEnvelope<ShadowDataScanRecord>;
}

export async function recordDisposition(
  scanId: string,
  payload: DPODispositionRequest,
): Promise<ShadowDataScanRecord> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/shadow-data/scans/${encodeURIComponent(scanId)}/disposition`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
  );
  if (!response.ok) {
    throw await parseErrorResponse(response);
  }
  return (await response.json()) as ShadowDataScanRecord;
}

export async function downloadShadowExport(scanId: string, format: ExportFormat): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/shadow-data/scans/${encodeURIComponent(scanId)}/export?format=${format}`,
  );
  if (!response.ok) {
    throw await parseErrorResponse(response);
  }

  const blob = await response.blob();
  const ext = format === "markdown" ? "md" : format;
  const filename = `shadow_${scanId}.${ext}`;
  const url = window.URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.URL.revokeObjectURL(url);
}
