import type { BadgeTone } from "../components/StatusBadge";
import type {
  DPAStatus,
  EvaluatedVendor,
  VendorCriticality,
  VendorSeverity,
} from "../types/vendors";

export const DPA_LABELS: Record<DPAStatus, string> = {
  signed: "Firmado",
  in_negotiation: "En negociación",
  missing: "Ausente",
  expired: "Vencido",
};

export const DPA_TONES: Record<DPAStatus, BadgeTone> = {
  signed: "ok",
  in_negotiation: "warning",
  missing: "critical",
  expired: "critical",
};

export const CRITICALITY_LABELS: Record<VendorCriticality, string> = {
  low: "Baja",
  medium: "Media",
  high: "Alta",
};

export const CRITICALITY_TONES: Record<VendorCriticality, BadgeTone> = {
  low: "neutral",
  medium: "warning",
  high: "critical",
};

export const CHECKLIST_LABELS: { key: Exclude<keyof EvaluatedVendor["vendor"]["art28_clauses_checklist"], "breach_notification_hours">; label: string }[] = [
  { key: "documented_instructions", label: "Instrucciones documentadas (Art. 28.3.a)" },
  { key: "confidentiality_commitment", label: "Compromiso de confidencialidad (Art. 28.3.b)" },
  { key: "security_art32", label: "Medidas técnicas y organizativas Art. 32 (Art. 28.3.c)" },
  { key: "subprocessor_authorization", label: "Autorización / control de subencargados (Art. 28.2)" },
  { key: "dsar_and_breach_assistance", label: "Asistencia DSAR y brechas (Art. 28.3.e–f)" },
  { key: "deletion_or_return_on_exit", label: "Supresión o devolución al finalizar (Art. 28.3.g)" },
  { key: "audit_rights", label: "Derecho de auditoría e inspección (Art. 28.3.h)" },
];

export interface VendorKpis {
  total: number;
  dpaGaps: number;
  internationalTransfers: number;
  impactedRatCount: number;
}

const SEVERITY_WEIGHT: Record<VendorSeverity, number> = {
  critical: 3,
  high: 2,
  medium: 1,
};

export function computeVendorKpis(items: EvaluatedVendor[]): VendorKpis {
  const impacted = new Set<string>();
  let dpaGaps = 0;
  let internationalTransfers = 0;

  for (const item of items) {
    if (item.vendor.dpa_status === "missing" || item.vendor.dpa_status === "expired") {
      dpaGaps += 1;
    }
    if (item.vendor.international_transfer) {
      internationalTransfers += 1;
    }
    if (item.signals.length > 0) {
      for (const ratId of item.vendor.linked_rat_ids) {
        impacted.add(ratId);
      }
    }
  }

  return {
    total: items.length,
    dpaGaps,
    internationalTransfers,
    impactedRatCount: impacted.size,
  };
}

export function sortVendorsByRisk(items: EvaluatedVendor[]): EvaluatedVendor[] {
  return [...items].sort((a, b) => {
    const scoreA = a.signals.reduce((sum, s) => sum + SEVERITY_WEIGHT[s.severity], 0);
    const scoreB = b.signals.reduce((sum, s) => sum + SEVERITY_WEIGHT[s.severity], 0);
    if (scoreB !== scoreA) {
      return scoreB - scoreA;
    }
    return a.vendor.id.localeCompare(b.vendor.id);
  });
}
