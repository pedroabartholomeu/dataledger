import type { LedgerEventsResponse, LedgerVerificationResult } from "../types/ledger";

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

export async function fetchLedgerEvents(params?: {
  module?: string;
  q?: string;
  limit?: number;
}): Promise<LedgerEventsResponse> {
  const qs = new URLSearchParams();
  if (params?.module) qs.set("module", params.module);
  if (params?.q) qs.set("q", params.q);
  if (params?.limit) qs.set("limit", String(params.limit));
  const suffix = qs.toString() ? `?${qs.toString()}` : "";
  const response = await fetch(`${API_BASE}/api/v1/ledger/events${suffix}`);
  if (!response.ok) {
    throw new Error(`No se pudieron cargar los eventos del ledger (HTTP ${response.status}).`);
  }
  const json = (await response.json()) as Envelope<LedgerEventsResponse>;
  return json.data;
}

export async function verifyLedgerChain(): Promise<LedgerVerificationResult> {
  const response = await fetch(`${API_BASE}/api/v1/ledger/verify`);
  if (!response.ok) {
    throw new Error(`No se pudo verificar la cadena SHA-256 (HTTP ${response.status}).`);
  }
  const json = (await response.json()) as Envelope<LedgerVerificationResult>;
  return json.data;
}

export async function downloadLedgerExport(format: "json" | "pdf"): Promise<void> {
  const response = await fetch(`${API_BASE}/api/v1/ledger/export?format=${format}`);
  await triggerBlobDownload(response, `audit_ledger.${format}`);
}

export async function downloadAepdDossierZip(): Promise<void> {
  const response = await fetch(`${API_BASE}/api/v1/dossier/export`, { method: "POST" });
  await triggerBlobDownload(response, "DataLedger_Dossier.zip");
}
