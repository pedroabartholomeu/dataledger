import type { DeadlineStatus, EvaluatedIncident, RegulatoryDeadline } from "../types/incidents";

export interface IncidentKpis {
  totalTickets: number;
  urgentOrOverdueClocks: number;
  highOrVeryHighRisk: number;
  pendingAwarenessCount: number;
}

const STATUS_PRIORITY: Record<DeadlineStatus, number> = {
  overdue: 0,
  due_soon: 1,
  active: 2,
  pending_awareness: 3,
  exempted: 4,
  submitted: 5,
  not_applicable: 6,
};

export function getMostUrgentClock(deadlines: RegulatoryDeadline[]): RegulatoryDeadline | null {
  const applicable = deadlines.filter((d) => d.applies);
  if (applicable.length === 0) {
    return null;
  }
  const sorted = [...applicable].sort((a, b) => {
    const diff = STATUS_PRIORITY[a.status] - STATUS_PRIORITY[b.status];
    if (diff !== 0) {
      return diff;
    }
    if (a.remaining_hours != null && b.remaining_hours != null) {
      return a.remaining_hours - b.remaining_hours;
    }
    return 0;
  });
  return sorted[0];
}

export function sortIncidentsByUrgency(items: EvaluatedIncident[]): EvaluatedIncident[] {
  return [...items].sort((a, b) => {
    const clockA = getMostUrgentClock(a.deadlines);
    const clockB = getMostUrgentClock(b.deadlines);
    const prioA = clockA ? STATUS_PRIORITY[clockA.status] : 99;
    const prioB = clockB ? STATUS_PRIORITY[clockB.status] : 99;
    if (prioA !== prioB) {
      return prioA - prioB;
    }
    const remA = clockA?.remaining_hours ?? Number.POSITIVE_INFINITY;
    const remB = clockB?.remaining_hours ?? Number.POSITIVE_INFINITY;
    if (remA !== remB) {
      return remA - remB;
    }
    return b.risk_breakdown.total_score - a.risk_breakdown.total_score;
  });
}

export function computeIncidentKpis(items: EvaluatedIncident[]): IncidentKpis {
  let urgentOrOverdueClocks = 0;
  let highOrVeryHighRisk = 0;
  let pendingAwarenessCount = 0;

  for (const item of items) {
    if (item.risk_breakdown.risk_level === "high" || item.risk_breakdown.risk_level === "very_high") {
      highOrVeryHighRisk += 1;
    }
    urgentOrOverdueClocks += item.deadlines.filter(
      (d) => d.applies && (d.status === "overdue" || d.status === "due_soon"),
    ).length;
    if (item.deadlines.some((d) => d.applies && d.status === "pending_awareness")) {
      pendingAwarenessCount += 1;
    }
  }

  return {
    totalTickets: items.length,
    urgentOrOverdueClocks,
    highOrVeryHighRisk,
    pendingAwarenessCount,
  };
}

export function formatRemainingHours(clock: RegulatoryDeadline): string {
  if (clock.status === "pending_awareness") {
    return "Pendiente constancia";
  }
  if (clock.status === "exempted") {
    return "Exención candidata";
  }
  if (clock.remaining_hours == null) {
    return clock.applies ? "Sin plazo fijo" : "No aplica";
  }
  if (clock.remaining_hours < 0) {
    return `${clock.remaining_hours.toFixed(1)}h vencido`;
  }
  return `+${clock.remaining_hours.toFixed(1)}h`;
}
