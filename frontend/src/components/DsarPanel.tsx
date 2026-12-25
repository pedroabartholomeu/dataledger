import { useMemo, useState } from "react";
import {
  DownloadSimple,
  Eye,
  PencilSimple,
  Plus,
  Trash,
  Warning,
} from "@phosphor-icons/react";

import { downloadAnalyticsExport } from "../api/dsarClient";
import type {
  DSARRightType,
  DSARSlaStatus,
  EvaluatedDSAR,
  PrivacyOpsExecutiveKPIs,
} from "../types/dsar";
import type { ExportFormat } from "../types/rat";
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
import { StatusBadge } from "./StatusBadge";

interface DsarPanelProps {
  requests: EvaluatedDSAR[];
  analytics: PrivacyOpsExecutiveKPIs | null;
  loading: boolean;
  onInspect: (requestId: string) => void;
  onEdit: (item: EvaluatedDSAR) => void;
  onDelete: (requestId: string) => Promise<void>;
  onCreateNew: () => void;
}

const EXPORT_FORMATS: { format: ExportFormat; label: string }[] = [
  { format: "pdf", label: "PDF" },
  { format: "csv", label: "CSV" },
  { format: "markdown", label: "MD" },
  { format: "json", label: "JSON" },
];

export function DsarPanel({
  requests,
  analytics,
  loading,
  onInspect,
  onEdit,
  onDelete,
  onCreateNew,
}: DsarPanelProps) {
  const [filters, setFilters] = useState<DsarFilters>({ right: "ALL", sla: "ALL" });
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [exportingFormat, setExportingFormat] = useState<ExportFormat | null>(null);
  const [exportError, setExportError] = useState<string | null>(null);

  const visibleRequests = useMemo(() => {
    return sortDsarByUrgency(filterDsarRequests(requests, filters));
  }, [requests, filters]);

  const handleExportAnalytics = async (format: ExportFormat) => {
    setExportingFormat(format);
    setExportError(null);
    try {
      await downloadAnalyticsExport(format);
    } catch (err) {
      setExportError(err instanceof Error ? err.message : "No se pudo exportar los KPIs.");
    } finally {
      setExportingFormat(null);
    }
  };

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
      <section className="rounded border border-[var(--border)] bg-[var(--surface)] p-4">
        <div className="flex flex-col gap-3 border-b border-[var(--border)] pb-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="font-heading text-base font-bold text-[var(--text-primary)]">
              Pulso Ejecutivo Privacy Ops (5 pilares)
            </h2>
            <p className="text-xs text-[var(--text-secondary)]">
              Resumen determinista transversal · RAT Vivo, Shadow Data, SOC ↔ DPO, DSAR y Proveedores Art. 28
            </p>
          </div>
          <div className="inline-flex items-center rounded border border-[var(--border)] bg-[var(--bg)] p-0.5">
            <span className="inline-flex items-center gap-1 px-2 text-xs text-[var(--text-secondary)]">
              <DownloadSimple size={14} aria-hidden="true" />
              Exportar KPIs
            </span>
            {EXPORT_FORMATS.map(({ format, label }) => (
              <button
                key={format}
                type="button"
                disabled={exportingFormat !== null}
                onClick={() => void handleExportAnalytics(format)}
                className="cursor-pointer rounded px-2.5 py-1 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--surface)] disabled:opacity-50"
              >
                {exportingFormat === format ? "..." : label}
              </button>
            ))}
          </div>
        </div>

        {exportError && (
          <p className="mt-2 text-xs text-[var(--critical)]">{exportError}</p>
        )}

        <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <div className="rounded border border-[var(--border)] bg-[var(--bg)] p-3">
            <p className="text-[11px] font-medium uppercase tracking-wide text-[var(--text-secondary)]">
              RAT Vivo
            </p>
            <p className="mt-1 font-heading text-2xl font-bold tabular-nums text-[var(--text-primary)]">
              {loading || !analytics ? "—" : `${analytics.rat_validated_pct.toFixed(1)}%`}
            </p>
            <p className="mt-1 text-xs tabular-nums text-[var(--text-secondary)]">
              {analytics
                ? `${analytics.rat_total_activities} actividades · ${analytics.rat_critical_findings} críticas · ${analytics.rat_dpia_required ?? 0} EIPD req. · ${(analytics.rat_ai_act_high_risk ?? 0) + (analytics.rat_ai_act_prohibited ?? 0)} IA alto riesgo/proh.`
                : "Sin datos"}
            </p>
          </div>

          <div className="rounded border border-[var(--border)] bg-[var(--bg)] p-3">
            <p className="text-[11px] font-medium uppercase tracking-wide text-[var(--text-secondary)]">
              Shadow Data
            </p>
            <p className="mt-1 font-heading text-2xl font-bold tabular-nums text-[var(--text-primary)]">
              {loading || !analytics ? "—" : analytics.shadow_pending_dispositions}
            </p>
            <p className="mt-1 text-xs tabular-nums text-[var(--text-secondary)]">
              {analytics
                ? `${analytics.shadow_total_scans} escaneos · ${analytics.shadow_critical_findings} hall. críticos`
                : "Sin datos"}
            </p>
          </div>

          <div className="rounded border border-[var(--border)] bg-[var(--bg)] p-3">
            <p className="text-[11px] font-medium uppercase tracking-wide text-[var(--text-secondary)]">
              SOC ↔ DPO
            </p>
            <p className="mt-1 font-heading text-2xl font-bold tabular-nums text-[var(--text-primary)]">
              {loading || !analytics ? "—" : analytics.incidents_urgent_clocks}
            </p>
            <p className="mt-1 text-xs tabular-nums text-[var(--text-secondary)]">
              {analytics
                ? `${analytics.incidents_total_tickets} tickets · ${analytics.incidents_high_risk} riesgo alto`
                : "Sin datos"}
            </p>
          </div>

          <div className="rounded border border-[var(--border)] bg-[var(--bg)] p-3">
            <p className="text-[11px] font-medium uppercase tracking-wide text-[var(--text-secondary)]">
              DSAR ARSOPOL
            </p>
            <p className="mt-1 font-heading text-2xl font-bold tabular-nums text-[var(--text-primary)]">
              {loading || !analytics ? "—" : `${analytics.dsar_sla_compliance_pct.toFixed(1)}%`}
            </p>
            <p className="mt-1 text-xs tabular-nums text-[var(--text-secondary)]">
              {analytics
                ? `${analytics.dsar_open_requests} abiertas · ${analytics.dsar_overdue_count} vencidas · prórr. ${analytics.dsar_extension_rate_pct.toFixed(1)}%`
                : "Sin datos"}
            </p>
          </div>

          <div className="rounded border border-[var(--border)] bg-[var(--bg)] p-3">
            <p className="text-[11px] font-medium uppercase tracking-wide text-[var(--text-secondary)]">
              Proveedores Art. 28
            </p>
            <p className="mt-1 font-heading text-2xl font-bold tabular-nums text-[var(--text-primary)]">
              {loading || !analytics ? "—" : analytics.vendors_total}
            </p>
            <p className="mt-1 text-xs tabular-nums text-[var(--text-secondary)]">
              {analytics
                ? `${analytics.vendors_dpa_gaps} sin DPA · ${analytics.vendors_critical_signals} críticas · ${analytics.vendors_rat_impacted} RAT imp. · ${(analytics.vendors_tia_high_risk ?? 0) + (analytics.vendors_tia_blocked ?? 0)} TIA riesgo/bloq.`
                : "Sin datos"}
            </p>
          </div>
        </div>
      </section>

      <section className="rounded border border-[var(--border)] bg-[var(--surface)]">
        <div className="border-b border-[var(--border)] px-4 py-3">
          <h3 className="font-heading text-sm font-bold text-[var(--text-primary)]">
            Cuellos de botella por departamento
          </h3>
          <p className="text-xs text-[var(--text-secondary)]">
            Marcados automáticamente si acumulan vencidas o tiempo medio de resolución superior a 20 días.
          </p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[var(--border)] bg-[var(--bg)] text-[11px] font-medium uppercase tracking-wide text-[var(--text-secondary)]">
                <th className="px-4 py-2.5">Departamento</th>
                <th className="px-4 py-2.5 text-right">Total</th>
                <th className="px-4 py-2.5 text-right">Abiertas</th>
                <th className="px-4 py-2.5 text-right">Vencidas</th>
                <th className="px-4 py-2.5 text-right">Prorrogadas</th>
                <th className="px-4 py-2.5 text-right">TM resolución</th>
                <th className="px-4 py-2.5 text-right">SLA</th>
                <th className="px-4 py-2.5">Estado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border)]">
              {!analytics || analytics.department_bottlenecks.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-5 text-center text-[var(--text-secondary)]">
                    No hay métricas por departamento todavía.
                  </td>
                </tr>
              ) : (
                analytics.department_bottlenecks.map((row) => (
                  <tr key={row.department} className="hover:bg-[var(--bg)]/60">
                    <td className="px-4 py-2.5 font-medium text-[var(--text-primary)]">
                      {row.department}
                    </td>
                    <td className="px-4 py-2.5 text-right tabular-nums">{row.total_requests}</td>
                    <td className="px-4 py-2.5 text-right tabular-nums">{row.open_requests}</td>
                    <td className="px-4 py-2.5 text-right tabular-nums">{row.overdue_count}</td>
                    <td className="px-4 py-2.5 text-right tabular-nums">{row.extended_count}</td>
                    <td className="px-4 py-2.5 text-right tabular-nums">
                      {row.avg_resolution_days === null ? "—" : `${row.avg_resolution_days.toFixed(1)}d`}
                    </td>
                    <td className="px-4 py-2.5 text-right tabular-nums">
                      {row.sla_compliance_pct.toFixed(1)}%
                    </td>
                    <td className="px-4 py-2.5">
                      {row.is_bottleneck ? (
                        <StatusBadge tone="critical">
                          <Warning size={12} aria-hidden="true" />
                          Cuello de botella
                        </StatusBadge>
                      ) : (
                        <StatusBadge tone="ok">En rango</StatusBadge>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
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
    </div>
  );
}
