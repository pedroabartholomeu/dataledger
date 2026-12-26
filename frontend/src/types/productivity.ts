export type StarterKitProfile = "pyme" | "ecommerce" | "clinic" | "saas";

export interface StarterKitInput {
  profile: StarterKitProfile;
  has_employees: boolean;
  has_web_newsletter: boolean;
  has_cctv: boolean;
  has_health_art9: boolean;
  has_non_eea_saas: boolean;
  uses_ai: boolean;
}

export interface StarterKitResult {
  profile: StarterKitProfile;
  created_rat_ids: string[];
  created_retention_ids: string[];
  created_vendor_ids: string[];
  created_capa_ids: string[];
  requires_human_review: boolean;
}

export interface CatalogTemplateItem {
  template_id: string;
  title: string;
  category: string;
  summary: string;
}

export interface TemplateCatalogResponse {
  rat_templates: CatalogTemplateItem[];
  vendor_templates: CatalogTemplateItem[];
}

export type RadarSource = "dsar" | "incidents" | "retention" | "training" | "vendors" | "capa";

export interface DeadlineRadarItem {
  item_id: string;
  source: RadarSource;
  entity_id: string;
  title: string;
  due_date: string;
  days_remaining: number;
  severity: "overdue" | "urgent" | "upcoming";
  target_route: string;
  legal_ref: string;
}

export interface BulkImportResult {
  imported_count: number;
  skipped_count: number;
  created_ids: string[];
  errors: string[];
}

export type DSARResponseTemplateType =
  | "ack"
  | "grant"
  | "extension_2m"
  | "partial_denial_block_art32";

export interface DSARResponseDocument {
  request_id: string;
  template: DSARResponseTemplateType;
  title: string;
  legal_ref: string;
  body_text: string;
  markdown: string;
  requires_human_review: boolean;
}

export interface PreInspectionCheck {
  id: string;
  label: string;
  passed: boolean;
  detail: string;
  target_route: string;
}

export interface PreInspectionStatus {
  all_passed: boolean;
  passed_count: number;
  total_checks: number;
  checks: PreInspectionCheck[];
}
