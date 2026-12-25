import type { LineageGraph } from "../types/lineage";
import type { AuditEnvelope } from "../types/rat";
import { API_BASE_URL, ApiError, parseApiErrorDetail } from "./ratClient";

export async function getLineageGraph(): Promise<AuditEnvelope<LineageGraph>> {
  const response = await fetch(`${API_BASE_URL}/api/v1/lineage/graph`);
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
  return (await response.json()) as AuditEnvelope<LineageGraph>;
}
