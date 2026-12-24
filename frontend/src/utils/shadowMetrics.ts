import type { TreatmentActivity } from "../types/rat";
import type { ShadowDataScanRecord } from "../types/shadow";

export interface ShadowKpis {
  totalScans: number;
  criticalFindings: number;
  pendingDispositions: number;
  totalPiiColumns: number;
}

export function computeShadowKpis(scans: ShadowDataScanRecord[]): ShadowKpis {
  let criticalFindings = 0;
  let pendingDispositions = 0;
  let totalPiiColumns = 0;

  for (const scan of scans) {
    totalPiiColumns += scan.column_findings.length;
    criticalFindings += scan.shadow_findings.filter((f) => f.severity === "critical").length;
    if (scan.dpo_disposition === "pending") {
      pendingDispositions += 1;
    }
  }

  return {
    totalScans: scans.length,
    criticalFindings,
    pendingDispositions,
    totalPiiColumns,
  };
}

export function buildRatDraftFromScan(scan: ShadowDataScanRecord): Partial<TreatmentActivity> {
  const categories = [...new Set(scan.column_findings.map((c) => c.inferred_rat_category))];
  const hasSpecial = scan.column_findings.some((c) => c.is_special_category_art9);
  const hasFinancial = scan.column_findings.some(
    (c) =>
      c.inferred_rat_category === "Financieros" ||
      c.detected_pii_types.includes("iban") ||
      c.detected_pii_types.includes("financial_indicator"),
  );
  const hasMinors = scan.column_findings.some((c) =>
    c.detected_pii_types.includes("minor_indicator"),
  );
  const suffix = scan.scan_id.replace(/^SHD-/, "").slice(0, 6);

  return {
    id: `RAT-SHD-${suffix}`,
    name: `Regularización: ${scan.filename_sanitized}`,
    department: scan.department_declared || "Por asignar",
    purpose: `Tratamiento detectado en escaneo Shadow Data (${scan.scan_id}). Revisar finalidad exacta antes de validar.`,
    legal_basis: "Art. 6.1.b RGPD",
    data_categories: categories,
    has_special_categories: hasSpecial,
    involves_financial_data: hasFinancial,
    involves_minors: hasMinors,
    review_cycle_months: hasSpecial ? 6 : 12,
    implemented_controls: ["CTRL-RBAC", "CTRL-BACKUP"],
    dpo_validated: false,
  };
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} B`;
  }
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}
