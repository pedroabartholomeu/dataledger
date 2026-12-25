import type {
  CAPAAction,
  CAPAActionCreate,
  CAPAActionUpdate,
  CAPASuggestion,
} from "../types/capa";

const API_BASE = import.meta.env.DEV ? "http://127.0.0.1:8000" : "";

interface Envelope<T> {
  data: T;
}

async function triggerBlobDownload(response: Response, fallbackFilename: string): Promise<void> {
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Error HTTP ${response.status}`);
  }
  const disposition = response.headers.get("Content-Disposition") ?? "";
  const match = /filename="?([^"]+)"?/.exec(disposition);
  const filename = match?.[1] ?? fallbackFilename;
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

export async function fetchCapaActions(params?: {
  status?: string;
  severity?: string;
  source_module?: string;
  q?: string;
}): Promise<CAPAAction[]> {
  const qs = new URLSearchParams();
  if (params?.status) qs.set("status", params.status);
  if (params?.severity) qs.set("severity", params.severity);
  if (params?.source_module) qs.set("source_module", params.source_module);
  if (params?.q) qs.set("q", params.q);
  const suffix = qs.toString() ? `?${qs.toString()}` : "";
  const response = await fetch(`${API_BASE}/api/v1/capa/actions${suffix}`);
  if (!response.ok) {
    throw new Error(`No se pudieron cargar las acciones CAPA (HTTP ${response.status}).`);
  }
  const json = (await response.json()) as Envelope<CAPAAction[]>;
  return json.data;
}

export async function fetchSuggestedCapaActions(): Promise<CAPASuggestion[]> {
  const response = await fetch(`${API_BASE}/api/v1/capa/suggested`);
  if (!response.ok) {
    throw new Error(`No se pudieron cargar las sugerencias CAPA (HTTP ${response.status}).`);
  }
  const json = (await response.json()) as Envelope<CAPASuggestion[]>;
  return json.data;
}

export async function createCapaAction(payload: CAPAActionCreate): Promise<CAPAAction> {
  const response = await fetch(`${API_BASE}/api/v1/capa/actions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Error al crear CAPA (HTTP ${response.status}).`);
  }
  const json = (await response.json()) as Envelope<CAPAAction>;
  return json.data;
}

export async function updateCapaAction(
  capaId: string,
  payload: CAPAActionUpdate,
): Promise<CAPAAction> {
  const response = await fetch(`${API_BASE}/api/v1/capa/actions/${encodeURIComponent(capaId)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Error al actualizar CAPA (HTTP ${response.status}).`);
  }
  const json = (await response.json()) as Envelope<CAPAAction>;
  return json.data;
}

export async function downloadCapaExport(format: "csv" | "pdf"): Promise<void> {
  const response = await fetch(`${API_BASE}/api/v1/capa/export?format=${format}`);
  await triggerBlobDownload(response, `planes_accion_capa.${format}`);
}
