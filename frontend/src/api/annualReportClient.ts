import type { AuditSnapshotDiff, AuditSnapshotRecord } from "../types/annualReport";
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

export async function downloadAnnualReport(
  format: "pdf" | "markdown",
  startDate?: string,
  endDate?: string,
): Promise<void> {
  const params = new URLSearchParams({ format });
  if (startDate) params.set("start_date", startDate);
  if (endDate) params.set("end_date", endDate);
  const response = await fetch(`${API_BASE_URL}/api/v1/annual-report/export?${params.toString()}`);
  if (!response.ok) {
    throw await parseError(response);
  }
  const blob = await response.blob();
  const disposition = response.headers.get("Content-Disposition") ?? "";
  const match = disposition.match(/filename="([^"]+)"/i);
  const fallback = format === "pdf" ? "Memoria_Anual_DPO.pdf" : "Memoria_Anual_DPO.md";
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = match?.[1] ?? fallback;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}

export async function listAuditSnapshots(): Promise<AuditSnapshotRecord[]> {
  const response = await fetch(`${API_BASE_URL}/api/v1/annual-report/snapshots`);
  if (!response.ok) {
    throw await parseError(response);
  }
  const body = (await response.json()) as { items: AuditSnapshotRecord[] };
  return body.items;
}

export async function fetchAuditSnapshotDiff(snapshotId: string): Promise<AuditSnapshotDiff> {
  const params = new URLSearchParams({ snapshot_id: snapshotId });
  const response = await fetch(`${API_BASE_URL}/api/v1/annual-report/diff?${params.toString()}`);
  if (!response.ok) {
    throw await parseError(response);
  }
  const body = (await response.json()) as { data: AuditSnapshotDiff };
  return body.data;
}
