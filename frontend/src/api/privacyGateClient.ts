import type {
  PrivacyGateAssessment,
  PrivacyGateInput,
  PrivacyGateListPayload,
  ProvisionedEntities,
} from "../types/privacyGate";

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

export async function listPrivacyGateAssessments(): Promise<PrivacyGateListPayload> {
  const res = await fetch(`${API_BASE}/api/v1/privacy-gate/assessments`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<PrivacyGateListPayload>).data;
}

export async function createPrivacyGateAssessment(
  payload: PrivacyGateInput
): Promise<PrivacyGateAssessment> {
  const res = await fetch(`${API_BASE}/api/v1/privacy-gate/assessments`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<PrivacyGateAssessment>).data;
}

export async function recordPrivacyGateDecision(
  gateId: string,
  decision: "approved_to_launch" | "blocked_pending_remediation",
  rationale: string,
  actor = "dpo"
): Promise<PrivacyGateAssessment> {
  const res = await fetch(
    `${API_BASE}/api/v1/privacy-gate/assessments/${encodeURIComponent(gateId)}/decision`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ decision, rationale, actor }),
    }
  );
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<PrivacyGateAssessment>).data;
}

export async function provisionPrivacyGateEntities(
  gateId: string
): Promise<ProvisionedEntities> {
  const res = await fetch(
    `${API_BASE}/api/v1/privacy-gate/assessments/${encodeURIComponent(gateId)}/provision`,
    { method: "POST" }
  );
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return ((await res.json()) as Envelope<ProvisionedEntities>).data;
}

export async function downloadPrivacyGatePdf(gateId: string): Promise<void> {
  await downloadFile(
    `${API_BASE}/api/v1/privacy-gate/assessments/${encodeURIComponent(gateId)}/export?format=pdf`,
    `privacy_gate_${gateId}.pdf`
  );
}
