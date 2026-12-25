export interface LedgerEvent {
  seq_id: number;
  event_id: string;
  occurred_at_utc: string;
  actor: string;
  module: string;
  action: string;
  entity_id: string;
  payload_summary_json: string;
  prev_hash: string;
  event_hash: string;
}

export interface LedgerEventsResponse {
  total: number;
  limit: number;
  offset: number;
  head_hash: string;
  status: "valid" | "tampered" | "empty";
  events: LedgerEvent[];
}

export interface LedgerVerificationResult {
  status: "valid" | "tampered" | "empty";
  total_events: number;
  first_broken_seq_id: number | null;
  broken_reason: string | null;
  head_hash: string;
  rules_version: string;
  verified_at_utc: string;
  requires_human_review: boolean;
}
