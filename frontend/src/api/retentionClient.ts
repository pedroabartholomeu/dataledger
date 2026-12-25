import type {
  RetentionCertificate,
  RetentionCertificateCreate,
  RetentionScheduleInput,
  RetentionScheduleItem,
} from "../types/retention";

const API_BASE = import.meta.env.DEV ? "http://127.0.0.1:8000" : "";

interface Envelope<T> {
  data: T;
}

async function triggerBlobDownload(url: string, fallbackName: string): Promise<void> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  const disp = response.headers.get("Content-Disposition") ?? "";
  const match = /filename="?([^"]+)"?/.exec(disp);
  const blob = await response.blob();
  const objectUrl = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = objectUrl;
  link.download = match?.[1] ?? fallbackName;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(objectUrl);
}

export async function listRetentionSchedules(): Promise<RetentionScheduleItem[]> {
  const res = await fetch(`${API_BASE}/api/v1/retention/schedules`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<RetentionScheduleItem[]>).data;
}

export async function saveRetentionSchedule(
  activityId: string,
  payload: RetentionScheduleInput,
): Promise<void> {
  const res = await fetch(
    `${API_BASE}/api/v1/retention/schedules/${encodeURIComponent(activityId)}`,
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
  );
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
}

export async function emitRetentionCertificate(
  activityId: string,
  payload: RetentionCertificateCreate,
): Promise<RetentionCertificate> {
  const res = await fetch(
    `${API_BASE}/api/v1/retention/schedules/${encodeURIComponent(activityId)}/certificates`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
  );
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as { certificate: RetentionCertificate }).certificate;
}

export async function downloadRetentionCertificatePdf(certId: string): Promise<void> {
  await triggerBlobDownload(
    `${API_BASE}/api/v1/retention/certificates/${encodeURIComponent(certId)}/export?format=pdf`,
    `${certId}.pdf`,
  );
}

export async function downloadRetentionExport(format: "csv" | "pdf"): Promise<void> {
  await triggerBlobDownload(
    `${API_BASE}/api/v1/retention/export?format=${format}`,
    `calendario_retencion.${format}`,
  );
}
