import type {
  DPOOpinion,
  DPOOpinionCreate,
  DPOOpinionDecisionUpdate,
  DPOOpinionListResponse,
} from "../types/opinions";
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

export async function listDpoOpinions(): Promise<DPOOpinionListResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/opinions`);
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as DPOOpinionListResponse;
}

export async function createDpoOpinion(payload: DPOOpinionCreate): Promise<DPOOpinion> {
  const response = await fetch(`${API_BASE_URL}/api/v1/opinions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw await parseError(response);
  }
  const body = (await response.json()) as { data: DPOOpinion };
  return body.data;
}

export async function updateDpoOpinionDecision(
  opinionId: string,
  payload: DPOOpinionDecisionUpdate,
): Promise<DPOOpinion> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/opinions/${encodeURIComponent(opinionId)}/decision`,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
  );
  if (!response.ok) {
    throw await parseError(response);
  }
  const body = (await response.json()) as { data: DPOOpinion };
  return body.data;
}

export async function downloadOpinionsCsv(): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/v1/opinions/export?format=csv`);
  if (!response.ok) {
    throw await parseError(response);
  }
  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "dictamenes_dpo_art39.csv";
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}

export async function downloadOpinionPdf(opinionId: string): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/opinions/${encodeURIComponent(opinionId)}/export?format=pdf`,
  );
  if (!response.ok) {
    throw await parseError(response);
  }
  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `dictamen_${opinionId}.pdf`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}
