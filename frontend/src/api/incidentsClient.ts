import type { AuditEnvelope, ExportFormat } from "../types/rat";
import type {
  DraftSummaryResponse,
  EvaluatedIncident,
  IncidentDecisionRecord,
  IncidentDetail,
  SecurityIncidentTicket,
} from "../types/incidents";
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

export async function listIncidents(): Promise<AuditEnvelope<EvaluatedIncident[]>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/incidents/tickets`);
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as AuditEnvelope<EvaluatedIncident[]>;
}

export async function getIncidentDetail(
  incidentId: string,
): Promise<AuditEnvelope<IncidentDetail>> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/incidents/tickets/${encodeURIComponent(incidentId)}`,
  );
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as AuditEnvelope<IncidentDetail>;
}

export async function upsertIncident(
  ticket: SecurityIncidentTicket,
): Promise<{ status: string } & EvaluatedIncident> {
  const response = await fetch(`${API_BASE_URL}/api/v1/incidents/tickets`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(ticket),
  });
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as { status: string } & EvaluatedIncident;
}

export async function deleteIncident(
  incidentId: string,
): Promise<{ status: string; incident_id: string }> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/incidents/tickets/${encodeURIComponent(incidentId)}`,
    { method: "DELETE" },
  );
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as { status: string; incident_id: string };
}

export async function addIncidentDecision(
  incidentId: string,
  decision: IncidentDecisionRecord,
): Promise<{ status: string; decision: IncidentDecisionRecord }> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/incidents/tickets/${encodeURIComponent(incidentId)}/decisions`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(decision),
    },
  );
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as { status: string; decision: IncidentDecisionRecord };
}

export async function generateIncidentDraft(incidentId: string): Promise<DraftSummaryResponse> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/incidents/tickets/${encodeURIComponent(incidentId)}/draft-summary`,
    { method: "POST" },
  );
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as DraftSummaryResponse;
}

export async function downloadIncidentExport(
  incidentId: string,
  format: ExportFormat,
): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/incidents/tickets/${encodeURIComponent(incidentId)}/export?format=${format}`,
  );
  if (!response.ok) {
    throw await parseError(response);
  }

  const blob = await response.blob();
  const ext = format === "markdown" ? "md" : format;
  const url = window.URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = `incident_${incidentId}.${ext}`;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.URL.revokeObjectURL(url);
}
