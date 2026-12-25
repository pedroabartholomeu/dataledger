import type {
  ActivityAuditDetail,
  AIActAssessmentInput,
  AIActAssessmentResult,
  AIActDecisionRequest,
  AuditEnvelope,
  DPIADecisionRequest,
  DPIAScreeningInput,
  DPIAScreeningResult,
  DPOReviewRecord,
  EvaluatedActivity,
  ExportFormat,
  HealthResponse,
  TechnicalControl,
  TreatmentActivity,
  UpsertResponse,
} from "../types/rat";

export function resolveApiBaseUrl(env?: {
  VITE_API_BASE_URL?: string;
  PROD?: boolean;
}): string {
  if (env?.VITE_API_BASE_URL !== undefined) {
    return env.VITE_API_BASE_URL.replace(/\/$/, "");
  }
  return env?.PROD ? "" : "http://127.0.0.1:8000";
}

export const API_BASE_URL = resolveApiBaseUrl(import.meta.env);

export class ApiError extends Error {
  status: number;
  fieldErrors: Record<string, string>;

  constructor(status: number, message: string, fieldErrors: Record<string, string> = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.fieldErrors = fieldErrors;
  }
}

export function parseApiErrorDetail(payload: unknown): {
  message: string;
  fieldErrors: Record<string, string>;
} {
  const fieldErrors: Record<string, string> = {};

  if (payload && typeof payload === "object" && "detail" in payload) {
    const detail = (payload as { detail: unknown }).detail;
    if (typeof detail === "string" && detail.trim()) {
      return { message: detail.trim(), fieldErrors };
    }
    if (Array.isArray(detail)) {
      const messages: string[] = [];
      for (const item of detail) {
        if (item && typeof item === "object" && "msg" in item) {
          const loc = Array.isArray((item as { loc?: unknown }).loc)
            ? (item as { loc: unknown[] }).loc.filter((part) => part !== "body").map(String)
            : [];
          const field = loc.length > 0 ? loc.join(".") : "general";
          const msg = String((item as { msg: unknown }).msg);
          fieldErrors[field] = msg;
          messages.push(loc.length > 0 ? `${field}: ${msg}` : msg);
        }
      }
      if (messages.length > 0) {
        return { message: messages.join(" | "), fieldErrors };
      }
    }
  }

  return { message: "Error inesperado al comunicar con la API.", fieldErrors };
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, init);
  if (!response.ok) {
    let payload: unknown = null;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
    const { message, fieldErrors } = parseApiErrorDetail(payload);
    throw new ApiError(response.status, message, fieldErrors);
  }
  return (await response.json()) as T;
}

export function getHealth(): Promise<HealthResponse> {
  return requestJson<HealthResponse>("/health");
}

export async function getControls(): Promise<Record<string, TechnicalControl>> {
  const envelope = await requestJson<AuditEnvelope<Record<string, TechnicalControl>>>(
    "/api/v1/rat/controls",
  );
  return envelope.data;
}

export function listActivities(): Promise<AuditEnvelope<EvaluatedActivity[]>> {
  return requestJson<AuditEnvelope<EvaluatedActivity[]>>("/api/v1/rat/activities");
}

export function upsertActivity(activity: TreatmentActivity): Promise<UpsertResponse> {
  return requestJson<UpsertResponse>("/api/v1/rat/activities", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(activity),
  });
}

export function getActivityAudit(activityId: string): Promise<AuditEnvelope<ActivityAuditDetail>> {
  return requestJson<AuditEnvelope<ActivityAuditDetail>>(
    `/api/v1/rat/activities/${encodeURIComponent(activityId)}/audit`,
  );
}

export function deleteActivity(
  activityId: string,
): Promise<{ status: string; activity_id: string }> {
  return requestJson<{ status: string; activity_id: string }>(
    `/api/v1/rat/activities/${encodeURIComponent(activityId)}`,
    { method: "DELETE" },
  );
}

export function addActivityReview(
  activityId: string,
  review: DPOReviewRecord,
): Promise<{ status: string; review: DPOReviewRecord }> {
  return requestJson<{ status: string; review: DPOReviewRecord }>(
    `/api/v1/rat/activities/${encodeURIComponent(activityId)}/reviews`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(review),
    },
  );
}

export function runDpiaScreening(
  activityId: string,
  input: DPIAScreeningInput,
): Promise<{ status: string; screening: DPIAScreeningResult }> {
  return requestJson<{ status: string; screening: DPIAScreeningResult }>(
    `/api/v1/rat/activities/${encodeURIComponent(activityId)}/dpia-screening`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(input),
    },
  );
}

export function listDpiaScreenings(
  activityId: string,
): Promise<AuditEnvelope<DPIAScreeningResult[]>> {
  return requestJson<AuditEnvelope<DPIAScreeningResult[]>>(
    `/api/v1/rat/activities/${encodeURIComponent(activityId)}/dpia-screenings`,
  );
}

export function saveDpiaDecision(
  activityId: string,
  screeningId: string,
  decision: DPIADecisionRequest,
): Promise<{ status: string; screening: DPIAScreeningResult }> {
  return requestJson<{ status: string; screening: DPIAScreeningResult }>(
    `/api/v1/rat/activities/${encodeURIComponent(activityId)}/dpia-screenings/${encodeURIComponent(screeningId)}/decision`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(decision),
    },
  );
}

export function runAiActAssessment(
  activityId: string,
  input: AIActAssessmentInput,
): Promise<{ status: string; assessment: AIActAssessmentResult }> {
  return requestJson<{ status: string; assessment: AIActAssessmentResult }>(
    `/api/v1/rat/activities/${encodeURIComponent(activityId)}/ai-act`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(input),
    },
  );
}

export function listAiActAssessments(
  activityId: string,
): Promise<AuditEnvelope<AIActAssessmentResult[]>> {
  return requestJson<AuditEnvelope<AIActAssessmentResult[]>>(
    `/api/v1/rat/activities/${encodeURIComponent(activityId)}/ai-act`,
  );
}

export function saveAiActDecision(
  activityId: string,
  assessmentId: string,
  decision: AIActDecisionRequest,
): Promise<{ status: string; assessment: AIActAssessmentResult }> {
  return requestJson<{ status: string; assessment: AIActAssessmentResult }>(
    `/api/v1/rat/activities/${encodeURIComponent(activityId)}/ai-act/${encodeURIComponent(assessmentId)}/decision`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(decision),
    },
  );
}

export async function downloadRatExport(format: ExportFormat): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/v1/rat/export?format=${format}`);
  if (!response.ok) {
    let payload: unknown = null;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
    const { message, fieldErrors } = parseApiErrorDetail(payload);
    throw new ApiError(response.status, message, fieldErrors);
  }

  const blob = await response.blob();
  const ext = format === "markdown" ? "md" : format;
  const filename = `rat_art30_export.${ext}`;
  const url = window.URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.URL.revokeObjectURL(url);
}
