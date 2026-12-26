import type {
  BulkImportResult,
  DeadlineRadarItem,
  DSARResponseDocument,
  DSARResponseTemplateType,
  PreInspectionStatus,
  StarterKitInput,
  StarterKitResult,
  TemplateCatalogResponse,
} from "../types/productivity";

const API_BASE = import.meta.env.DEV ? "http://127.0.0.1:8000" : "";

interface Envelope<T> {
  data: T;
}

async function downloadFile(url: string, fallback: string): Promise<void> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const blob = await res.blob();
  const objUrl = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = objUrl;
  link.download = fallback;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(objUrl);
}

export async function fetchTemplates(): Promise<TemplateCatalogResponse> {
  const res = await fetch(`${API_BASE}/api/v1/productivity/templates`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<TemplateCatalogResponse>).data;
}

export async function applyStarterKit(payload: StarterKitInput): Promise<StarterKitResult> {
  const res = await fetch(`${API_BASE}/api/v1/productivity/starter-kit/apply`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<StarterKitResult>).data;
}

export async function cloneRatTemplate(templateId: string): Promise<{ id: string; name: string }> {
  const res = await fetch(`${API_BASE}/api/v1/productivity/templates/rat/${encodeURIComponent(templateId)}`, {
    method: "POST",
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<{ id: string; name: string }>).data;
}

export async function cloneVendorTemplate(templateId: string): Promise<{ id: string; name: string }> {
  const res = await fetch(`${API_BASE}/api/v1/productivity/templates/vendor/${encodeURIComponent(templateId)}`, {
    method: "POST",
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<{ id: string; name: string }>).data;
}

export async function fetchDeadlineRadar(days = 30): Promise<DeadlineRadarItem[]> {
  const res = await fetch(`${API_BASE}/api/v1/productivity/radar?days=${days}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<{ items: DeadlineRadarItem[] }>).data.items;
}

export async function downloadRadarIcs(days = 30): Promise<void> {
  await downloadFile(
    `${API_BASE}/api/v1/productivity/radar/export.ics?days=${days}`,
    "dataledger_radar_vencimientos.ics"
  );
}

export async function importRatRows(rows: Record<string, unknown>[]): Promise<BulkImportResult> {
  const res = await fetch(`${API_BASE}/api/v1/productivity/import/rat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ rows }),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<BulkImportResult>).data;
}

export async function importVendorRows(rows: Record<string, unknown>[]): Promise<BulkImportResult> {
  const res = await fetch(`${API_BASE}/api/v1/productivity/import/vendors`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ rows }),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<BulkImportResult>).data;
}

export async function fetchPreInspection(): Promise<PreInspectionStatus> {
  const res = await fetch(`${API_BASE}/api/v1/dossier/pre-inspection`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<PreInspectionStatus>).data;
}

export async function fetchDsarResponseTemplate(
  requestId: string,
  template: DSARResponseTemplateType
): Promise<DSARResponseDocument> {
  const res = await fetch(
    `${API_BASE}/api/v1/dsar/requests/${encodeURIComponent(requestId)}/response-template?template=${template}&format=json`
  );
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<DSARResponseDocument>).data;
}

export async function downloadDsarResponseTemplate(
  requestId: string,
  template: DSARResponseTemplateType,
  format: "markdown" | "pdf"
): Promise<void> {
  const ext = format === "markdown" ? "md" : "pdf";
  await downloadFile(
    `${API_BASE}/api/v1/dsar/requests/${encodeURIComponent(requestId)}/response-template?template=${template}&format=${format}`,
    `respuesta_dsar_${requestId}_${template}.${ext}`
  );
}
