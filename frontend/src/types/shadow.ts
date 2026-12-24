import type { FindingSeverity } from "./rat";

export type PIIType =
  | "dni"
  | "nie"
  | "iban"
  | "email"
  | "phone_es"
  | "full_name"
  | "birth_date"
  | "ip_address"
  | "health_indicator"
  | "minor_indicator"
  | "financial_indicator"
  | "credentials"
  | "quasi_identifier";

export interface ColumnFinding {
  column_name: string;
  sheet_name: string;
  detected_pii_types: PIIType[];
  inferred_rat_category: string;
  detection_method: "header_keyword" | "value_pattern" | "both";
  match_ratio: number;
  sample_hits_count: number;
  is_special_category_art9: boolean;
  confidence: "high" | "medium";
}

export interface ShadowDataFinding {
  finding_id: string;
  scan_id: string;
  rule_triggered:
    | "R-SHD-01"
    | "R-SHD-02"
    | "R-SHD-03"
    | "R-SHD-04"
    | "R-SHD-05"
    | "R-SHD-06";
  severity: FindingSeverity;
  column_name?: string | null;
  inferred_category: string;
  legal_ref: string;
  explanation: string;
  candidate_rat_ids: string[];
  requires_human_review: boolean;
}

export type DispositionStatus =
  | "pending"
  | "confirmed_shadow_data"
  | "mapped_to_rat"
  | "false_positive";

export interface DPODispositionRequest {
  dpo_disposition: "confirmed_shadow_data" | "mapped_to_rat" | "false_positive";
  reviewed_by: string;
  review_note: string;
}

export interface ShadowDataScanRecord {
  scan_id: string;
  scanned_at_utc: string;
  filename_sanitized: string;
  file_format: "csv" | "xlsx";
  file_size_bytes: number;
  file_sha256: string;
  department_declared?: string | null;
  linked_rat_id?: string | null;
  rows_sampled: number;
  columns_analyzed: number;
  rules_version: string;
  column_findings: ColumnFinding[];
  shadow_findings: ShadowDataFinding[];
  dpo_disposition: DispositionStatus;
  reviewed_by?: string | null;
  review_note?: string | null;
}
