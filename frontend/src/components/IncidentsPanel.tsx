import { useState } from "react";
import {
  ClockCountdown,
  Eye,
  HourglassMedium,
  PencilSimple,
  Plus,
  ShieldWarning,
  Siren,
  Trash,
} from "@phosphor-icons/react";

import type {
  ContainmentStatus,
  DeadlineStatus,
  EvaluatedIncident,
  RiskLevel,
} from "../types/incidents";
import {
  computeIncidentKpis,
  formatRemainingHours,
  getMostUrgentClock,
  sortIncidentsByUrgency,
} from "../utils/incidentMetrics";
import { StatusBadge, type BadgeTone } from "./StatusBadge";

interface IncidentsPanelProps {
  incidents: EvaluatedIncident[];
  loading: boolean;
  onInspect: (incidentId: string) => void;
  onEdit: (item: EvaluatedIncident) => void;
  onDelete: (incidentId: string) => Promise<void>;
  onCreateNew: () => void;
}

const RISK_META: Record<RiskLevel, { label: string; tone: BadgeTone }> = {
  low: { label: "Bajo", tone: "ok" },
  medium: { label: "Medio", tone: "warning" },
  high: { label: "Alto", tone: "warning" },
  very_high: { label: "Muy alto", tone: "critical" },
};

const CONTAINMENT_LABELS: Record<ContainmentStatus, string> = {
  investigating: "En investigación",
  contained: "Contenido",
  eradicated: "Erradicado",
  closed: "Cerrado",
};

const CLOCK_TONE: Record<DeadlineStatus, BadgeTone> = {
  overdue: "critical",
  due_soon: "warning",
  active: "accent",
  pending_awareness: "warning",
  exempted: "accent",
  submitted: "ok",
  not_applicable: "neutral",
};

export function IncidentsPanel({
  incidents,
  loading,
  onInspect,
  onEdit,
  onDelete,
  onCreateNew,
}: IncidentsPanelProps) {
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const kpis = computeIncidentKpis(incidents);
  const ordered = sortIncidentsByUrgency(incidents);

  const handleConfirmDelete = async (incidentId: string) => {
    setDeletingId(incidentId);
    try {
      await onDelete(incidentId);
    } finally {
      setDeletingId(null);
      setConfirmDeleteId(null);
    }
  };

  const cards = [
    {
      label: "Tickets SOC",
      value: String(kpis.totalTickets),
      detail: "Expedientes activos",
      icon: Siren,
      toneClass: "text-[var(--text-primary)]",
    },
    {
      label: "Relojes urgentes / vencidos",
      value: String(kpis.urgentOrOverdueClocks),
      detail: "NIS2 24h / RGPD 72h",
      icon: ClockCountdown,
      toneClass: kpis.urgentOrOverdueClocks > 0 ? "text-[var(--critical)]" : "text-[var(--ok)]",
    },
    {
      label: "Riesgo alto / muy alto",
      value: String(kpis.highOrVeryHighRisk),
      detail: "Matriz ENISA / AEPD",
      icon: ShieldWarning,
      toneClass: kpis.highOrVeryHighRisk > 0 ? "text-[var(--warning)]" : "text-[var(--text-primary)]",
    },
    {
      label: "Sin constancia formal",
      value: String(kpis.pendingAwarenessCount),
      detail: "Relojes pendientes de constancia",
      icon: HourglassMedium,
      toneClass: kpis.pendingAwarenessCount > 0 ? "text-[var(--accent)]" : "text-[var(--text-primary)]",
    },
  ];

  return (
    <div className="space-y-5">
      <section aria-label="Indicadores SOC y DPO" className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {cards.map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.label} className="rounded border border-[var(--border)] bg-[var(--surface)] px-4 py-3.5">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-medium text-[var(--text-secondary)]">{card.label}</span>
                <Icon size={16} className="text-[var(--text-secondary)]" aria-hidden="true" />
              </div>
              {loading ? (
                <div className="mt-2.5 space-y-2">
                  <div className="h-7 w-14 animate-pulse rounded bg-[var(--border)]" />
                  <div className="h-3.5 w-28 animate-pulse rounded bg-[var(--border)]/70" />
                </div>
              ) : (
                <>
                  <p className={`mt-1.5 font-heading text-2xl font-bold tracking-tight tabular-nums ${card.toneClass}`}>
                    {card.value}
                  </p>
                  <p className="mt-0.5 text-xs text-[var(--text-secondary)]">{card.detail}</p>
                </>
              )}
            </div>
          );
        })}
      </section>

      <section className="rounded border border-[var(--border)] bg-[var(--surface)]">
        <div className="flex items-center justify-between border-b border-[var(--border)] px-4 py-3">
          <h2 className="font-heading text-base font-bold text-[var(--text-primary)]">
            Cola de triaje SOC ↔ DPO (priorizada por urgencia de reloj)
          </h2>
          <span className="text-[11px] text-[var(--text-secondary)] tabular-nums">
            {ordered.length} ticket(s)
          </span>
        </div>

        {loading ? (
          <div className="space-y-3 p-4">
            {[1, 2, 3].map((n) => (
              <div key={n} className="h-12 w-full animate-pulse rounded bg-[var(--border)]/60" />
            ))}
          </div>
        ) : ordered.length === 0 ? (
          <div className="flex flex-col items-center justify-center px-6 py-12 text-center">
            <p className="font-heading text-base font-semibold text-[var(--text-primary)]">
              Sin tickets SOC ↔ DPO registrados
            </p>
            <p className="mt-1.5 text-xs text-[var(--text-secondary)]">
              Crea un ticket técnico o carga los casos ficticios con{" "}
              <code className="rounded border border-[var(--border)] bg-[var(--bg)] px-1.5 py-0.5 font-mono text-[11px]">
                python scripts/seed_demo_data.py
              </code>
              .
            </p>
            <button
              type="button"
              onClick={onCreateNew}
              className="mt-4 inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)] hover:opacity-90"
            >
              <Plus size={14} weight="bold" aria-hidden="true" />
              Registrar ticket SOC
            </button>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[820px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-[var(--border)] bg-[var(--bg)]/60 text-[11px] font-medium tracking-wide text-[var(--text-secondary)] uppercase">
                  <th className="px-4 py-2.5">ID</th>
                  <th className="px-4 py-2.5">Incidente / Origen</th>
                  <th className="px-4 py-2.5">Riesgo ENISA</th>
                  <th className="px-4 py-2.5">Reloj prioritario</th>
                  <th className="px-4 py-2.5">RAT vinculados</th>
                  <th className="px-4 py-2.5">Contención</th>
                  <th className="px-4 py-2.5 text-right">Acciones</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]">
                {ordered.map((item) => {
                  const { ticket, risk_breakdown: risk, deadlines } = item;
                  const urgent = getMostUrgentClock(deadlines);
                  const riskMeta = RISK_META[risk.risk_level];
                  const confirming = confirmDeleteId === ticket.incident_id;

                  return (
                    <tr key={ticket.incident_id} className="transition-colors hover:bg-[var(--bg)]/50">
                      <td className="px-4 py-3 font-mono text-[11px] font-medium whitespace-nowrap text-[var(--text-primary)] tabular-nums">
                        {ticket.incident_id}
                      </td>
                      <td className="px-4 py-3">
                        <button
                          type="button"
                          onClick={() => onInspect(ticket.incident_id)}
                          className="cursor-pointer text-left font-medium text-[var(--text-primary)] hover:underline"
                        >
                          {ticket.title}
                        </button>
                        <div className="mt-0.5 text-[11px] text-[var(--text-secondary)] tabular-nums">
                          {ticket.source_system} · {ticket.estimated_affected_subjects} afectados est.
                        </div>
                      </td>
                      <td className="px-4 py-3 tabular-nums">
                        <StatusBadge tone={riskMeta.tone}>
                          {riskMeta.label} · {risk.total_score.toFixed(2)}
                        </StatusBadge>
                      </td>
                      <td className="px-4 py-3 tabular-nums">
                        {urgent ? (
                          <div className="space-y-0.5">
                            <StatusBadge tone={CLOCK_TONE[urgent.status]}>
                              {urgent.clock_id} · {formatRemainingHours(urgent)}
                            </StatusBadge>
                          </div>
                        ) : (
                          <StatusBadge tone="neutral">No aplica</StatusBadge>
                        )}
                      </td>
                      <td className="px-4 py-3 font-mono text-[11px] text-[var(--text-secondary)]">
                        {ticket.linked_rat_ids.join(", ") || "—"}
                      </td>
                      <td className="px-4 py-3">
                        <StatusBadge tone="neutral">
                          {CONTAINMENT_LABELS[ticket.containment_status]}
                        </StatusBadge>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center justify-end gap-1">
                          {confirming ? (
                            <>
                              <button
                                type="button"
                                disabled={deletingId === ticket.incident_id}
                                onClick={() => handleConfirmDelete(ticket.incident_id)}
                                className="cursor-pointer rounded border border-[var(--critical)] bg-[var(--critical)] px-2 py-1 text-[11px] font-medium text-white disabled:opacity-50"
                              >
                                {deletingId === ticket.incident_id ? "..." : "Confirmar"}
                              </button>
                              <button
                                type="button"
                                onClick={() => setConfirmDeleteId(null)}
                                className="cursor-pointer rounded border border-[var(--border)] px-2 py-1 text-[11px] text-[var(--text-secondary)] hover:bg-[var(--bg)]"
                              >
                                Cancelar
                              </button>
                            </>
                          ) : (
                            <>
                              <button
                                type="button"
                                onClick={() => onInspect(ticket.incident_id)}
                                aria-label={`Inspeccionar ${ticket.incident_id}`}
                                title="Ver matriz ENISA y relojes"
                                className="inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded border border-[var(--border)] text-[var(--text-primary)] hover:bg-[var(--bg)]"
                              >
                                <Eye size={14} aria-hidden="true" />
                              </button>
                              <button
                                type="button"
                                onClick={() => onEdit(item)}
                                aria-label={`Editar ${ticket.incident_id}`}
                                title="Editar ticket"
                                className="inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded border border-[var(--border)] text-[var(--text-primary)] hover:bg-[var(--bg)]"
                              >
                                <PencilSimple size={14} aria-hidden="true" />
                              </button>
                              <button
                                type="button"
                                onClick={() => setConfirmDeleteId(ticket.incident_id)}
                                aria-label={`Eliminar ${ticket.incident_id}`}
                                title="Eliminar ticket"
                                className="inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded border border-[var(--border)] text-[var(--text-secondary)] hover:border-[var(--critical)] hover:text-[var(--critical)]"
                              >
                                <Trash size={14} aria-hidden="true" />
                              </button>
                            </>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
