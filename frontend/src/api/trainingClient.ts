import type {
  TrainingItem,
  TrainingSessionCreate,
  TrainingSessionUpdate,
} from "../types/training";

const API_BASE = import.meta.env.DEV ? "http://127.0.0.1:8000" : "";

interface Envelope<T> {
  data: T;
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

export async function listTrainingSessions(): Promise<TrainingItem[]> {
  const res = await fetch(`${API_BASE}/api/v1/training/sessions`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<TrainingItem[]>).data;
}

export async function createTrainingSession(
  payload: TrainingSessionCreate,
): Promise<TrainingItem> {
  const res = await fetch(`${API_BASE}/api/v1/training/sessions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<TrainingItem>).data;
}

export async function updateTrainingSession(
  sessionId: string,
  payload: TrainingSessionUpdate,
): Promise<TrainingItem> {
  const res = await fetch(`${API_BASE}/api/v1/training/sessions/${encodeURIComponent(sessionId)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<TrainingItem>).data;
}

export async function downloadTrainingExport(format: "csv" | "pdf"): Promise<void> {
  await downloadFile(
    `${API_BASE}/api/v1/training/export?format=${format}`,
    `formacion_concienciacion.${format}`,
  );
}
