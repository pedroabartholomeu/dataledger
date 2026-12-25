import type {
  DPIAFullDecision,
  DPIAFullInput,
  DPIAFullResult,
  LIAAssessmentInput,
  LIAAssessmentResult,
  LIADecision,
  TOMSControlsInput,
  TOMSControlsRecord,
  TOMSSignal,
  VendorSecurityPostureInput,
  VendorSecurityPostureRecord,
  VendorSecuritySignal,
} from "../types/risk";

const API_BASE = import.meta.env.DEV ? "http://127.0.0.1:8000" : "";

interface Envelope<T> {
  data: T;
}

async function triggerPdfDownload(url: string, fallbackName: string): Promise<void> {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`No se pudo descargar el PDF (HTTP ${response.status}).`);
  }
  const disp = response.headers.get("Content-Disposition") ?? "";
  const match = /filename="?([^"]+)"?/.exec(disp);
  const blob = await response.blob();
  const objectUrl = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = objectUrl;
  link.download = match?.[1] ?? fallbackName;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(objectUrl);
}

export async function listDpiaFull(activityId: string): Promise<DPIAFullResult[]> {
  const res = await fetch(`${API_BASE}/api/v1/rat/activities/${encodeURIComponent(activityId)}/dpia-full`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<DPIAFullResult[]>).data;
}

export async function createDpiaFull(
  activityId: string,
  payload: DPIAFullInput,
): Promise<DPIAFullResult> {
  const res = await fetch(`${API_BASE}/api/v1/rat/activities/${encodeURIComponent(activityId)}/dpia-full`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as { assessment: DPIAFullResult }).assessment;
}

export async function decideDpiaFull(
  activityId: string,
  assessmentId: string,
  body: { dpo_decision: DPIAFullDecision; dpo_rationale: string; decided_by: string },
): Promise<DPIAFullResult> {
  const res = await fetch(
    `${API_BASE}/api/v1/rat/activities/${encodeURIComponent(activityId)}/dpia-full/${encodeURIComponent(assessmentId)}/decision`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    },
  );
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as { assessment: DPIAFullResult }).assessment;
}

export async function downloadDpiaFullPdf(
  activityId: string,
  assessmentId: string,
): Promise<void> {
  await triggerPdfDownload(
    `${API_BASE}/api/v1/rat/activities/${encodeURIComponent(activityId)}/dpia-full/${encodeURIComponent(assessmentId)}/export?format=pdf`,
    `eipd_full_${assessmentId}.pdf`,
  );
}

export async function listLia(activityId: string): Promise<LIAAssessmentResult[]> {
  const res = await fetch(`${API_BASE}/api/v1/rat/activities/${encodeURIComponent(activityId)}/lia`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<LIAAssessmentResult[]>).data;
}

export async function createLia(
  activityId: string,
  payload: LIAAssessmentInput,
): Promise<LIAAssessmentResult> {
  const res = await fetch(`${API_BASE}/api/v1/rat/activities/${encodeURIComponent(activityId)}/lia`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as { lia: LIAAssessmentResult }).lia;
}

export async function decideLia(
  activityId: string,
  liaId: string,
  body: { dpo_decision: LIADecision; dpo_rationale: string; decided_by: string },
): Promise<LIAAssessmentResult> {
  const res = await fetch(
    `${API_BASE}/api/v1/rat/activities/${encodeURIComponent(activityId)}/lia/${encodeURIComponent(liaId)}/decision`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    },
  );
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as { lia: LIAAssessmentResult }).lia;
}

export async function downloadLiaPdf(activityId: string, liaId: string): Promise<void> {
  await triggerPdfDownload(
    `${API_BASE}/api/v1/rat/activities/${encodeURIComponent(activityId)}/lia/${encodeURIComponent(liaId)}/export?format=pdf`,
    `lia_${liaId}.pdf`,
  );
}

export async function getToms(
  activityId: string,
): Promise<{ toms: TOMSControlsRecord | null; signals: TOMSSignal[] }> {
  const res = await fetch(`${API_BASE}/api/v1/rat/activities/${encodeURIComponent(activityId)}/toms`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<{ toms: TOMSControlsRecord | null; signals: TOMSSignal[] }>).data;
}

export async function saveToms(
  activityId: string,
  payload: TOMSControlsInput,
): Promise<{ toms: TOMSControlsRecord; signals: TOMSSignal[] }> {
  const res = await fetch(`${API_BASE}/api/v1/rat/activities/${encodeURIComponent(activityId)}/toms`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return (await res.json()) as { toms: TOMSControlsRecord; signals: TOMSSignal[] };
}

export async function getVendorSecurityPosture(vendorId: string): Promise<{
  security_posture: VendorSecurityPostureRecord | null;
  security_signals: VendorSecuritySignal[];
}> {
  const res = await fetch(
    `${API_BASE}/api/v1/vendors/processors/${encodeURIComponent(vendorId)}/security-posture`,
  );
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return (
    (await res.json()) as Envelope<{
      security_posture: VendorSecurityPostureRecord | null;
      security_signals: VendorSecuritySignal[];
    }>
  ).data;
}

export async function saveVendorSecurityPosture(
  vendorId: string,
  payload: VendorSecurityPostureInput,
): Promise<{
  security_posture: VendorSecurityPostureRecord;
  security_signals: VendorSecuritySignal[];
}> {
  const res = await fetch(
    `${API_BASE}/api/v1/vendors/processors/${encodeURIComponent(vendorId)}/security-posture`,
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
  );
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return (await res.json()) as {
    security_posture: VendorSecurityPostureRecord;
    security_signals: VendorSecuritySignal[];
  };
}
