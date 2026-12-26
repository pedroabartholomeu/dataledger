import { useMemo, useState } from "react";
import { EnvelopeSimple, Eye, PencilSimple, Plus, Trash } from "@phosphor-icons/react";

import type {
  DSARRightType,
  DSARSlaStatus,
  EvaluatedDSAR,
  PrivacyOpsExecutiveKPIs,
} from "../types/dsar";
import {
  filterDsarRequests,
  formatDaysRemaining,
  RIGHT_LABELS,
  SLA_LABELS,
  SLA_TONES,
  sortDsarByUrgency,
  STATUS_LABELS,
  type DsarFilters,
} from "../utils/dsarMetrics";
import { DsarResponseModal } from "./DsarResponseModal";
import { StatusBadge } from "./StatusBadge";

interface DsarPanelProps {
  requests: EvaluatedDSAR[];
  analytics?: PrivacyOpsExecutiveKPIs | null;
  loading: boolean;
  onInspect: (requestId: string) => void;
  onEdit: (item: EvaluatedDSAR) => void;
  onDelete: (requestId: string) => Promise<void>;
  onCreateNew: () => void;
  onNotify?: (message: string) => void;
}

export function DsarPanel({
  requests,
  analytics,
  loading,
  onInspect,
  onEdit,
  onDelete,
  onCreateNew,
  onNotify,
}: DsarPanelProps) {
  const [filters, setFilters] = useState<DsarFilters>({ right: "ALL", sla: "ALL" });
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [responseRequestId, setResponseRequestId] = useState<string | null>(null);

  const visibleRequests = useMemo(() => {
    return sortDsarByUrgency(filterDsarRequests(requests, filters));
  }, [requests, filters]);

  const handleDelete = async (requestId: string) => {
    setDeletingId(requestId);
    try {
      await onDelete(requestId);
      setConfirmDeleteId(null);
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <div className="space-y-5">
      <section className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded border border-[var(--border)] bg-[var(--surface)] px-4 py-3.5">
          <span className="text-xs font-medium text-[var(--text-secondary)]">Solicitudes abiertas</span>
          <p className="mt-1 font-heading text-2xl font-bold tabular-nums text-[var(--text-primary)]">
            {loading ? "—" : (analytics?.dsar_open_requests ?? requests.length)}
          </p>
          <p className="mt-0.5 text-xs text-[var(--text-secondary)]">Total registradas: {requests.length}</p>
        </div>
        <div className="rounded border border-[var(--border)] bg-[var(--surface)] px-4 py-3.5">
          <span className="text-xs font-medium text-[var(--text-secondary)]">Vencidas (Art. 12.3)</span>
          <p
            className={`mt-1 font-heading text-2xl font-bold tabular-nums ${
              (analytics?.dsar_overdue_count ?? 0) > 0 ? "text-[var(--critical)]" : "text-[var(--ok)]"
            }`}
          >
            {loading || !analytics ? "—" : analytics.dsar_overdue_count}
          </p>
          <p className="mt-0.5 text-xs text-[var(--text-secondary)]">Requieren escalado inmediato</p>
        </div>
        <div className="rounded border border-[var(--border)] bg-[var(--surface)] px-4 py-3.5">
          <span className="text-xs font-medium text-[var(--text-secondary)]">Cumplimiento SLA</span>
          <p className="mt-1 font-heading text-2xl font-bold tabular-nums text-[var(--text-primary)]">
            {loading || !analytics ? "—" : `${analytics.dsar_sla_compliance_pct.toFixed(1)}%`}
          </p>
          <p className="mt-0.5 text-xs text-[var(--text-secondary)]">Plazo 1 mes / prórroga 2 meses</p>
        </div>
        <div className="rounded border border-[var(--border)] bg-[var(--surface)] px-4 py-3.5">
          <span className="text-xs font-medium text-[var(--text-secondary)]">Tasa de prórroga</span>
          <p className="mt-1 font-heading text-2xl font-bold tabular-nums text-[var(--text-primary)]">
            {loading || !analytics ? "—" : `${analytics.dsar_extension_rate_pct.toFixed(1)}%`}
          </p>
          <p className="mt-0.5 text-xs text-[var(--text-secondary)]">
            TM resolución: {analytics?.dsar_avg_resolution_days == null ? "—" : `${analytics.dsar_avg_resolution_days.toFixed(1)}d`}
          </p>
        </div>
      </section>

      <section className="rounded border border-[var(--border)] bg-[var(--surface)]">
        <div className="flex flex-col gap-3 border-b border-[var(--border)] px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h3 className="font-heading text-sm font-bold text-[var(--text-primary)]">
              Cola de solicitudes ARSOPOL ({visibleRequests.length}/{requests.length})
            </h3>
            <p className="text-xs text-[var(--text-secondary)]">
              Ordenadas por urgencia de plazo Art. 12.3 RGPD (vencida &gt; próxima &gt; en plazo &gt; cumplida).
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Filtrar por derecho ARSOPOL"
              value={filters.right}
              onChange={(e) =>
                setFilters((prev) => ({
                  ...prev,
                  right: e.target.value as DSARRightType | "ALL",
                }))
              }
              className="rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs text-[var(--text-primary)]"
            >
              <option value="ALL">Todos los derechos</option>
              {(Object.keys(RIGHT_LABELS) as DSARRightType[]).map((right) => (
                <option key={right} value={right}>
                  {RIGHT_LABELS[right]}
                </option>
              ))}
            </select>

            <select
              aria-label="Filtrar por estado SLA"
              value={filters.sla}
              onChange={(e) =>
                setFilters((prev) => ({
                  ...prev,
                  sla: e.target.value as DSARSlaStatus | "ALL",
                }))
              }
              className="rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs text-[var(--text-primary)]"
            >
              <option value="ALL">Todos los SLA</option>
              {(Object.keys(SLA_LABELS) as DSARSlaStatus[]).map((sla) => (
                <option key={sla} value={sla}>
                  {SLA_LABELS[sla]}
                </option>
              ))}
            </select>

            <button
              type="button"
              onClick={onCreateNew}
              className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-2.5 py-1.5 text-xs font-medium text-[var(--surface)] hover:opacity-90"
            >
              <Plus size={13} weight="bold" aria-hidden="true" />
              Nueva DSAR
            </button>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[var(--border)] bg-[var(--bg)] text-[11px] font-medium uppercase tracking-wide text-[var(--text-secondary)]">
                <th className="px-4 py-2.5">ID / Titular</th>
                <th className="px-4 py-2.5">Derecho</th>
                <th className="px-4 py-2.5">Departamento</th>
                <th className="px-4 py-2.5">Estado</th>
                <th className="px-4 py-2.5">Vence (Art. 12.3)</th>
                <th className="px-4 py-2.5">SLA</th>
                <th className="px-4 py-2.5 text-right">Alertas</th>
                <th className="px-4 py-2.5 text-right">Acciones</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border)]">
              {visibleRequests.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-8 text-center text-[var(--text-secondary)]">
                    No hay solicitudes DSAR que coincidan con los filtros actuales.
                  </td>
                </tr>
              ) : (
                visibleRequests.map((item) => {
                  const { request, evaluation, alerts } = item;
                  const isConfirming = confirmDeleteId === request.request_id;
                  return (
                    <tr key={request.request_id} className="hover:bg-[var(--bg)]/60">
                      <td className="px-4 py-2.5">
                        <div className="font-mono text-xs font-medium text-[var(--text-primary)]">
                          {request.request_id}
                        </div>
                        <div className="text-[11px] text-[var(--text-secondary)]">
                          {request.requester_ref}
                        </div>
                      </td>
                      <td className="px-4 py-2.5 text-[var(--text-primary)]">
                        {RIGHT_LABELS[request.right_type]}
                      </td>
                      <td className="px-4 py-2.5 text-[var(--text-secondary)]">
                        {request.department_assigned}
                      </td>
                      <td className="px-4 py-2.5">
                        <StatusBadge tone="neutral">{STATUS_LABELS[request.status]}</StatusBadge>
                      </td>
                      <td className="px-4 py-2.5 tabular-nums text-[var(--text-primary)]">
                        <div>{evaluation.effective_due_date}</div>
                        <div className="text-[11px] text-[var(--text-secondary)]">
                          {formatDaysRemaining(evaluation)}
                        </div>
                      </td>
                      <td className="px-4 py-2.5">
                        <StatusBadge tone={SLA_TONES[evaluation.sla_status]}>
                          {SLA_LABELS[evaluation.sla_status]}
                        </StatusBadge>
                      </td>
                      <td className="px-4 py-2.5 text-right tabular-nums">
                        {alerts.length > 0 ? (
                          <StatusBadge tone="warning">{alerts.length}</StatusBadge>
                        ) : (
                          <span className="text-[var(--text-secondary)]">0</span>
                        )}
                      </td>
                      <td className="px-4 py-2.5 text-right">
                        <div className="inline-flex items-center gap-1">
                          <button
                            type="button"
                            onClick={() => setResponseRequestId(request.request_id)}
                            title="Generar respuesta determinista"
                            className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-[11px] font-medium text-[var(--text-primary)] hover:bg-[var(--surface)]"
                          >
                            <EnvelopeSimple size={13} aria-hidden="true" />
                            Generar respuesta
                          </button>
                          <button
                            type="button"
                            onClick={() => onInspect(request.request_id)}
                            title="Ver detalle y borrador"
                            className="inline-flex cursor-pointer items-center rounded border border-[var(--border)] p-1.5 text-[var(--text-primary)] hover:bg-[var(--bg)]"
                          >
                            <Eye size={14} aria-hidden="true" />
                          </button>
                          <button
                            type="button"
                            onClick={() => onEdit(item)}
                            title="Editar solicitud"
                            className="inline-flex cursor-pointer items-center rounded border border-[var(--border)] p-1.5 text-[var(--text-primary)] hover:bg-[var(--bg)]"
                          >
                            <PencilSimple size={14} aria-hidden="true" />
                          </button>
                          {isConfirming ? (
                            <button
                              type="button"
                              disabled={deletingId === request.request_id}
                              onClick={() => void handleDelete(request.request_id)}
                              className="cursor-pointer rounded border border-[var(--critical)] bg-[var(--critical)] px-2 py-1 text-[11px] font-medium text-white disabled:opacity-50"
                            >
                              {deletingId === request.request_id ? "..." : "Confirmar"}
                            </button>
                          ) : (
                            <button
                              type="button"
                              onClick={() => setConfirmDeleteId(request.request_id)}
                              title="Eliminar solicitud"
                              className="inline-flex cursor-pointer items-center rounded border border-[var(--border)] p-1.5 text-[var(--critical)] hover:bg-[var(--critical)]/10"
                            >
                              <Trash size={14} aria-hidden="true" />
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </section>

      <DsarResponseModal
        requestId={responseRequestId}
        onClose={() => setResponseRequestId(null)}
        onCopied={(msg) => onNotify?.(msg)}
      />
    </div>
  );
}
