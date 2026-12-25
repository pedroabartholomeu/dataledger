const API_BASE = import.meta.env.DEV ? "http://127.0.0.1:8000" : "";

interface Envelope<T> {
  data: T;
}

export interface LayeredNoticeData {
  activity_id: string;
  activity_name: string;
  rules_version: string;
  banner: string;
  has_special_categories: boolean;
  has_international_transfers: boolean;
  uses_ai: boolean;
  layer_1: { field: string; value: string }[];
  layer_2: { section: string; content: string }[];
  requires_human_review: boolean;
}

export interface DpaDraftData {
  vendor_id: string;
  vendor_name: string;
  rules_version: string;
  banner: string;
  clauses: { number: string; title: string; body: string }[];
  annex_i_subprocessors: { name: string; country: string; purpose: string }[];
  requires_human_review: boolean;
}

async function downloadFile(url: string, fallback: string): Promise<void> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const disp = res.headers.get("Content-Disposition") ?? "";
  const match = /filename="?([^"]+)"?/.exec(disp);
  const blob = await res.blob();
  const objUrl = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = objUrl;
  link.download = match?.[1] ?? fallback;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(objUrl);
}

export async function fetchLayeredNotice(
  activityId: string,
  preview = true,
): Promise<LayeredNoticeData> {
  const res = await fetch(
    `${API_BASE}/api/v1/docgen/rat/${encodeURIComponent(activityId)}/layered-notice?format=json&preview=${preview}`,
  );
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<LayeredNoticeData>).data;
}

export async function fetchLayeredNoticeText(
  activityId: string,
  format: "html" | "md",
): Promise<string> {
  const res = await fetch(
    `${API_BASE}/api/v1/docgen/rat/${encodeURIComponent(activityId)}/layered-notice?format=${format}`,
  );
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.text();
}

export async function downloadLayeredNoticePdf(activityId: string): Promise<void> {
  await downloadFile(
    `${API_BASE}/api/v1/docgen/rat/${encodeURIComponent(activityId)}/layered-notice?format=pdf`,
    `clausula_art11_${activityId}.pdf`,
  );
}

export async function fetchDpaDraft(vendorId: string, preview = true): Promise<DpaDraftData> {
  const res = await fetch(
    `${API_BASE}/api/v1/docgen/vendors/${encodeURIComponent(vendorId)}/dpa-draft?format=json&preview=${preview}`,
  );
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<DpaDraftData>).data;
}

export async function fetchDpaDraftMarkdown(vendorId: string): Promise<string> {
  const res = await fetch(
    `${API_BASE}/api/v1/docgen/vendors/${encodeURIComponent(vendorId)}/dpa-draft?format=md`,
  );
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.text();
}

export async function downloadDpaDraftPdf(vendorId: string): Promise<void> {
  await downloadFile(
    `${API_BASE}/api/v1/docgen/vendors/${encodeURIComponent(vendorId)}/dpa-draft?format=pdf`,
    `dpa_borrador_${vendorId}.pdf`,
  );
}
