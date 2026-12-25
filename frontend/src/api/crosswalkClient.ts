import type { CrosswalkMatrixResult } from "../types/crosswalk";

const API_BASE = import.meta.env.DEV ? "http://127.0.0.1:8000" : "";

interface Envelope<T> {
  data: T;
}

export async function fetchCrosswalkMatrix(): Promise<CrosswalkMatrixResult> {
  const res = await fetch(`${API_BASE}/api/v1/crosswalk/matrix`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<CrosswalkMatrixResult>).data;
}

export async function downloadCrosswalkExport(format: "csv" | "pdf"): Promise<void> {
  const res = await fetch(`${API_BASE}/api/v1/crosswalk/export?format=${format}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const blob = await res.blob();
  const objUrl = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = objUrl;
  link.download = `crosswalk_multinormativo.${format}`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(objUrl);
}
