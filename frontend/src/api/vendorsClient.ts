import type { AuditEnvelope, ExportFormat } from "../types/rat";
import type {
  EvaluatedVendor,
  TIAAssessmentInput,
  TIAAssessmentResult,
  TIADecisionRequest,
  VendorAssessmentEvent,
  VendorAuditDetail,
  VendorProcessor,
} from "../types/vendors";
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

export async function listVendors(): Promise<AuditEnvelope<EvaluatedVendor[]>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/vendors/processors`);
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as AuditEnvelope<EvaluatedVendor[]>;
}

export async function getVendorAudit(
  vendorId: string,
): Promise<AuditEnvelope<VendorAuditDetail>> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/vendors/processors/${encodeURIComponent(vendorId)}/audit`,
  );
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as AuditEnvelope<VendorAuditDetail>;
}

export async function upsertVendor(
  vendor: VendorProcessor,
  isEditing: boolean,
): Promise<{ status: string } & EvaluatedVendor> {
  const url = isEditing
    ? `${API_BASE_URL}/api/v1/vendors/processors/${encodeURIComponent(vendor.id)}`
    : `${API_BASE_URL}/api/v1/vendors/processors`;
  const response = await fetch(url, {
    method: isEditing ? "PUT" : "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(vendor),
  });
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as { status: string } & EvaluatedVendor;
}

export async function deleteVendor(
  vendorId: string,
): Promise<{ status: string; vendor_id: string }> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/vendors/processors/${encodeURIComponent(vendorId)}`,
    { method: "DELETE" },
  );
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as { status: string; vendor_id: string };
}

export async function addVendorEvent(
  vendorId: string,
  event: VendorAssessmentEvent,
): Promise<{ status: string; event: VendorAssessmentEvent }> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/vendors/processors/${encodeURIComponent(vendorId)}/events`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(event),
    },
  );
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as { status: string; event: VendorAssessmentEvent };
}

export async function downloadVendorsExport(format: ExportFormat): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/v1/vendors/export?format=${format}`);
  if (!response.ok) {
    throw await parseError(response);
  }
  const blob = await response.blob();
  const ext = format === "markdown" ? "md" : format;
  const url = window.URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = `encargados_art28.${ext}`;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.URL.revokeObjectURL(url);
}

export async function runVendorTia(
  vendorId: string,
  input: TIAAssessmentInput,
): Promise<{ status: string; tia: TIAAssessmentResult }> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/vendors/processors/${encodeURIComponent(vendorId)}/tia`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(input),
    },
  );
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as { status: string; tia: TIAAssessmentResult };
}

export async function listVendorTias(
  vendorId: string,
): Promise<AuditEnvelope<TIAAssessmentResult[]>> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/vendors/processors/${encodeURIComponent(vendorId)}/tias`,
  );
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as AuditEnvelope<TIAAssessmentResult[]>;
}

export async function saveVendorTiaDecision(
  vendorId: string,
  tiaId: string,
  decision: TIADecisionRequest,
): Promise<{ status: string; tia: TIAAssessmentResult }> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/vendors/processors/${encodeURIComponent(vendorId)}/tias/${encodeURIComponent(tiaId)}/decision`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(decision),
    },
  );
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as { status: string; tia: TIAAssessmentResult };
}
