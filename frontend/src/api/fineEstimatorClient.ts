import type {
  FineEstimationResult,
  FinePrefillResponse,
  FineSimulationInput,
} from "../types/fineEstimator";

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

export async function simulateEdpbFine(
  payload: FineSimulationInput
): Promise<FineEstimationResult> {
  const res = await fetch(`${API_BASE}/api/v1/fine-estimator/simulate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<FineEstimationResult>).data;
}

export async function fetchFinePrefill(params: {
  source_incident_id?: string;
  source_activity_id?: string;
}): Promise<FinePrefillResponse> {
  const qs = new URLSearchParams();
  if (params.source_incident_id) qs.set("source_incident_id", params.source_incident_id);
  if (params.source_activity_id) qs.set("source_activity_id", params.source_activity_id);
  const res = await fetch(`${API_BASE}/api/v1/fine-estimator/prefill?${qs.toString()}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<FinePrefillResponse>).data;
}

export async function listFineEstimations(): Promise<FineEstimationResult[]> {
  const res = await fetch(`${API_BASE}/api/v1/fine-estimator/assessments`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<{ items: FineEstimationResult[]; total: number }>).data.items;
}

export async function saveFineEstimation(
  payload: FineSimulationInput
): Promise<FineEstimationResult> {
  const res = await fetch(`${API_BASE}/api/v1/fine-estimator/assessments`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<FineEstimationResult>).data;
}

export async function downloadFineEstimationPdf(estimationId: string): Promise<void> {
  await downloadFile(
    `${API_BASE}/api/v1/fine-estimator/assessments/${encodeURIComponent(estimationId)}/export?format=pdf`,
    `exposicion_cepd_${estimationId}.pdf`
  );
}
