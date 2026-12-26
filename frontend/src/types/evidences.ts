export type EvidenceEntityType =
  | "rat"
  | "vendors"
  | "capa"
  | "training"
  | "incidents"
  | "dpo_opinions";

export type EvidenceIntegrityStatus = "verified" | "tampered" | "missing";

export interface EvidenceVaultItem {
  evidence_id: string;
  entity_type: EvidenceEntityType;
  entity_id: string;
  original_filename: string;
  stored_filename: string;
  content_type: string;
  size_bytes: number;
  sha256_hash: string;
  uploaded_at_utc: string;
  uploaded_by: string;
  notes: string;
  requires_human_review: boolean;
}

export interface EvidenceIntegrityResult {
  evidence_id: string;
  original_filename: string;
  entity_type: EvidenceEntityType;
  entity_id: string;
  expected_sha256: string;
  actual_sha256: string | null;
  status: EvidenceIntegrityStatus;
  checked_at_utc: string;
}

export interface EvidenceBulkVerifyResponse {
  total: number;
  verified_count: number;
  tampered_count: number;
  missing_count: number;
  items: EvidenceIntegrityResult[];
}
