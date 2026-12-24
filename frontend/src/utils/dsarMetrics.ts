import type { BadgeTone } from "../components/StatusBadge";
import type {
  DSARDeadlineEvaluation,
  DSARRightType,
  DSARSlaStatus,
  DSARStatus,
  EvaluatedDSAR,
  IdentityStatus,
} from "../types/dsar";

export const RIGHT_LABELS: Record<DSARRightType, string> = {
  access: "Acceso",
  rectification: "Rectificación",
  erasure: "Supresión",
  restriction: "Limitación",
  portability: "Portabilidad",
  objection: "Oposición",
  automated_decision: "Dec. automatizadas",
};

export const STATUS_LABELS: Record<DSARStatus, string> = {
  received: "Recibida",
  identity_check: "Verificación ID",
  in_progress: "En tramitación",
  extended: "Prorrogada (+2m)",
  responded: "Respondida",
  refused: "Denegada",
  closed: "Cerrada",
};

export const IDENTITY_LABELS: Record<IdentityStatus, string> = {
  not_required: "No requerida",
  pending: "Pendiente",
  verified: "Verificada",
  failed: "Fallida",
};

export const SLA_LABELS: Record<DSARSlaStatus, string> = {
  overdue: "Vencida",
  due_soon: "Próxima a vencer",
  breached: "Fuera de plazo",
  on_track: "En plazo",
  met: "Cumplido",
};

export const SLA_TONES: Record<DSARSlaStatus, BadgeTone> = {
  overdue: "critical",
  due_soon: "warning",
  breached: "critical",
  on_track: "ok",
  met: "ok",
};

const SLA_PRIORITY: Record<DSARSlaStatus, number> = {
  overdue: 0,
  due_soon: 1,
  breached: 2,
  on_track: 3,
  met: 4,
};

export interface DsarFilters {
  right: DSARRightType | "ALL";
  sla: DSARSlaStatus | "ALL";
}

export function sortDsarByUrgency(items: EvaluatedDSAR[]): EvaluatedDSAR[] {
  return [...items].sort((a, b) => {
    const prioDiff = SLA_PRIORITY[a.evaluation.sla_status] - SLA_PRIORITY[b.evaluation.sla_status];
    if (prioDiff !== 0) {
      return prioDiff;
    }
    const remA = a.evaluation.days_remaining ?? Number.MAX_SAFE_INTEGER;
    const remB = b.evaluation.days_remaining ?? Number.MAX_SAFE_INTEGER;
    if (remA !== remB) {
      return remA - remB;
    }
    return a.request.request_id.localeCompare(b.request.request_id);
  });
}

export function formatDaysRemaining(evaluation: DSARDeadlineEvaluation): string {
  if (evaluation.sla_status === "met") {
    return "Cumplido";
  }
  if (evaluation.sla_status === "breached") {
    return "Fuera de plazo";
  }
  if (evaluation.days_remaining === null) {
    return "—";
  }
  if (evaluation.days_remaining < 0) {
    return `${evaluation.days_remaining}d vencida`;
  }
  if (evaluation.days_remaining === 0) {
    return "Vence hoy";
  }
  return `+${evaluation.days_remaining}d`;
}

export function filterDsarRequests(
  items: EvaluatedDSAR[],
  filters: DsarFilters,
): EvaluatedDSAR[] {
  return items.filter((item) => {
    if (filters.right !== "ALL" && item.request.right_type !== filters.right) {
      return false;
    }
    if (filters.sla !== "ALL" && item.evaluation.sla_status !== filters.sla) {
      return false;
    }
    return true;
  });
}
