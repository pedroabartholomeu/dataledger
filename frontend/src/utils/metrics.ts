import type { BadgeTone } from "../components/StatusBadge";
import type {
  AIActAssessmentResult,
  DPIAScreeningResult,
  EvaluatedActivity,
  LegalBasisArt6,
} from "../types/rat";

export function getDpiaBadgeMeta(
  screening?: DPIAScreeningResult | null,
): { label: string; tone: BadgeTone } {
  if (!screening) {
    return { label: "Sin cribado", tone: "neutral" };
  }
  if (screening.dpo_decision === "exempted_with_rationale") {
    return { label: "Exenta DPO", tone: "neutral" };
  }
  if (screening.outcome === "dpia_required") {
    return { label: "EIPD Req.", tone: "critical" };
  }
  if (screening.outcome === "dpia_recommended") {
    return { label: "Revisar", tone: "warning" };
  }
  return { label: "No req.", tone: "ok" };
}

export function getAiActBadgeMeta(
  assessment?: AIActAssessmentResult | null,
): { label: string; tone: BadgeTone } | null {
  if (!assessment || assessment.risk_tier === "not_applicable") {
    return null;
  }
  if (assessment.risk_tier === "prohibited") {
    return { label: "IA Prohibida", tone: "critical" };
  }
  if (assessment.risk_tier === "high_risk") {
    return { label: "IA Alto Riesgo", tone: "critical" };
  }
  if (assessment.risk_tier === "limited_risk") {
    return { label: "IA Limitado", tone: "accent" };
  }
  return { label: "IA Mínimo", tone: "ok" };
}

export interface RatKpis {
  totalActivities: number;
  totalFindings: number;
  criticalFindings: number;
  compliantActivities: number;
  validatedByDpo: number;
}

export type ComplianceFilter = "all" | "with_gaps" | "compliant";

export interface ActivityFilters {
  search: string;
  department: string;
  status: ComplianceFilter;
}

export const LEGAL_BASIS_LABELS: Record<LegalBasisArt6, string> = {
  art_6_1_a: "Art. 6.1.a RGPD (Consentimiento)",
  art_6_1_b: "Art. 6.1.b RGPD (Ejecución de contrato)",
  art_6_1_c: "Art. 6.1.c RGPD (Obligación legal)",
  art_6_1_d: "Art. 6.1.d RGPD (Intereses vitales)",
  art_6_1_e: "Art. 6.1.e RGPD (Interés público)",
  art_6_1_f: "Art. 6.1.f RGPD (Interés legítimo)",
};

export function computeRatKpis(entries: EvaluatedActivity[]): RatKpis {
  let totalFindings = 0;
  let criticalFindings = 0;
  let compliantActivities = 0;
  let validatedByDpo = 0;

  for (const entry of entries) {
    totalFindings += entry.findings.length;
    criticalFindings += entry.findings.filter((f) => f.severity === "critical").length;
    if (entry.findings.length === 0) {
      compliantActivities += 1;
    }
    if (entry.activity.dpo_validated) {
      validatedByDpo += 1;
    }
  }

  return {
    totalActivities: entries.length,
    totalFindings,
    criticalFindings,
    compliantActivities,
    validatedByDpo,
  };
}

export function filterActivities(
  entries: EvaluatedActivity[],
  filters: ActivityFilters,
): EvaluatedActivity[] {
  const query = filters.search.trim().toLowerCase();

  return entries.filter((entry) => {
    const act = entry.activity;

    if (filters.department !== "ALL" && act.department !== filters.department) {
      return false;
    }

    if (filters.status === "with_gaps" && entry.findings.length === 0) {
      return false;
    }

    if (filters.status === "compliant" && entry.findings.length > 0) {
      return false;
    }

    if (!query) {
      return true;
    }

    const haystack = `${act.id} ${act.name} ${act.department} ${act.purpose} ${act.legal_basis}`.toLowerCase();
    return haystack.includes(query);
  });
}
