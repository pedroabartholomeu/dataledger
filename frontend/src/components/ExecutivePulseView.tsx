import { useState } from "react";
import { DownloadSimple, EnvelopeSimple, Warning } from "@phosphor-icons/react";

import { downloadAnalyticsExport } from "../api/dsarClient";
import type { PrivacyOpsExecutiveKPIs } from "../types/dsar";
import type { ExportFormat } from "../types/rat";
import { buildBottleneckFollowupEmail } from "../utils/followupEmails";
import type { AppViewId } from "../utils/navigation";
import { AlertGuidePopover } from "./AlertGuidePopover";
import { AnimatedNumber } from "./AnimatedNumber";
import { DeadlineRadarCard } from "./DeadlineRadarCard";
import { StatusBadge } from "./StatusBadge";

interface ExecutivePulseViewProps {
  analytics: PrivacyOpsExecutiveKPIs | null;
  loading: boolean;
  onNavigate: (view: AppViewId) => void;
  onNotify?: (message: string) => void;
}

const EXPORT_FORMATS: { format: ExportFormat; label: string }[] = [
  { format: "pdf", label: "PDF" },
  { format: "csv", label: "CSV" },
  { format: "markdown", label: "MD" },
  { format: "json", label: "JSON" },
];

export function ExecutivePulseView({
  analytics,
  loading,
  onNavigate,
  onNotify,
}: ExecutivePulseViewProps) {
  const [exportingFormat, setExportingFormat] = useState<ExportFormat | null>(null);
  const [exportError, setExportError] = useState<string | null>(null);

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

  const pillars: {
    key: string;
    label: string;
    value: string;
    detail: string;
    target: AppViewId;
  }[] = [
    {
      key: "rat",
      label: "RAT Vivo",
      value: loading || !analytics ? "—" : `${analytics.rat_validated_pct.toFixed(1)}%`,
      detail: analytics
        ? `${analytics.rat_total_activities} actividades · ${analytics.rat_dpia_art36_required ?? 0} Art. 36 · ${analytics.rat_toms_critical_gaps ?? 0} TOMs · ${analytics.retention_overdue_count ?? 0} retenc. venc.`
        : "Sin datos",
      target: "rat",
    },
    {
      key: "shadow",
      label: "Shadow Data",
      value: loading || !analytics ? "—" : String(analytics.shadow_pending_dispositions),
      detail: analytics
        ? `${analytics.shadow_total_scans} escaneos · ${analytics.shadow_critical_findings} hall. críticos`
        : "Sin datos",
      target: "shadow",
    },
    {
      key: "incidents",
      label: "SOC ↔ DPO",
      value: loading || !analytics ? "—" : String(analytics.incidents_urgent_clocks),
      detail: analytics
        ? `${analytics.incidents_total_tickets} tickets · ${analytics.incidents_high_risk} riesgo alto`
        : "Sin datos",
      target: "incidents",
    },
    {
      key: "dsar",
      label: "DSAR ARSOPOL",
      value: loading || !analytics ? "—" : `${analytics.dsar_sla_compliance_pct.toFixed(1)}%`,
      detail: analytics
        ? `${analytics.dsar_open_requests} abiertas · ${analytics.dsar_overdue_count} vencidas · prórr. ${analytics.dsar_extension_rate_pct.toFixed(1)}%`
        : "Sin datos",
      target: "dsar",
    },
    {
      key: "vendors",
      label: "Proveedores Art. 28",
      value: loading || !analytics ? "—" : String(analytics.vendors_total),
      detail: analytics
        ? `${analytics.vendors_dpa_gaps} sin DPA · ${analytics.vendors_critical_signals} críticas · ${(analytics.vendors_tia_high_risk ?? 0) + (analytics.vendors_tia_blocked ?? 0)} TIA · ${analytics.vendors_nis2_security_gaps ?? 0} NIS2`
        : "Sin datos",
      target: "vendors",
    },
    {
      key: "capa",
      label: "Planes CAPA",
      value: loading || !analytics ? "—" : String(analytics.capa_open_count ?? 0),
      detail: analytics
        ? `${analytics.capa_overdue_count ?? 0} vencidas · ${analytics.training_expired_count ?? 0} form. caduc. (${(analytics.training_avg_completion_pct ?? 0).toFixed(0)}%)`
        : "Sin datos",
      target: "capa",
    },
  ];

  return (
    <div className="space-y-3">
      <section className="rounded border border-[var(--border)] bg-[var(--surface)] p-3">
        <div className="flex flex-col gap-2 border-b border-[var(--border)] pb-2 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="font-heading text-sm font-bold text-[var(--text-primary)]">
              Pulso Ejecutivo Privacy Ops (5 pilares)
            </h2>
            <p className="text-[11px] text-[var(--text-secondary)]">
              Resumen determinista transversal · RAT Vivo, Shadow Data, SOC ↔ DPO, DSAR y Proveedores Art. 28
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => onNavigate("audit")}
              className="cursor-pointer rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--surface)]"
            >
              Memoria Anual
            </button>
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
                  className="cursor-pointer rounded px-2 py-0.5 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--surface)] disabled:opacity-50"
                >
                  {exportingFormat === format ? "..." : label}
                </button>
              ))}
            </div>
          </div>
        </div>

        {(analytics?.opinions_risk_assumed_count ?? 0) > 0 && (
          <div className="mt-2 flex flex-wrap items-center justify-between gap-2 rounded border border-amber-500/45 bg-amber-500/12 px-2.5 py-1.5 text-xs text-amber-900 dark:border-amber-400/45 dark:text-amber-200">
            <span className="flex items-center gap-1.5">
              <Warning size={14} className="shrink-0" aria-hidden="true" />
              <strong>{analytics?.opinions_risk_assumed_count}</strong> dictamen(es) DPO de riesgo Alto/Crítico han sido rechazados (riesgo asumido por Dirección).
            </span>
            <button
              type="button"
              onClick={() => onNavigate("opinions")}
              className="cursor-pointer rounded border border-amber-600/40 px-2 py-0.5 text-[11px] font-semibold hover:bg-amber-500/20"
            >
              Revisar dictámenes
            </button>
          </div>
        )}

        {exportError && <p className="mt-1.5 text-xs text-[var(--critical)]">{exportError}</p>}

        <div className="mt-2.5 grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-6">
          {pillars.map((pillar) => (
            <button
              key={pillar.key}
              type="button"
              onClick={() => onNavigate(pillar.target)}
              className="card-interactive cursor-pointer rounded border border-[var(--border)] bg-[var(--bg)] p-2.5 text-left hover:border-[var(--text-primary)]/40"
            >
              <p className="truncate text-[10px] font-medium uppercase tracking-wide text-[var(--text-secondary)]">
                {pillar.label}
              </p>
              <p className="mt-0.5 font-heading text-xl font-bold tabular-nums text-[var(--text-primary)]">
                {pillar.value}
              </p>
              <p className="mt-0.5 line-clamp-2 text-[11px] leading-snug tabular-nums text-[var(--text-secondary)]">
                {pillar.detail}
              </p>
            </button>
          ))}
        </div>
      </section>

      <section className="rounded border border-[var(--border)] bg-[var(--surface)] p-3">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border)] pb-2">
          <div>
            <h3 className="font-heading text-xs font-bold text-[var(--text-primary)]">
              Cobertura Multinormativa (5 marcos)
            </h3>
            <p className="text-[11px] text-[var(--text-secondary)]">
              Madurez viva sobre RGPD, LOPDGDD, NIS2, ENS y EU AI Act · Privacy Gate:{" "}
              <span className="font-mono font-semibold tabular-nums text-[var(--text-primary)]">
                {analytics?.privacy_gate_pending ?? 0}
              </span>{" "}
              pendientes de {analytics?.privacy_gate_total ?? 0}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => onNavigate("privacy_gate")}
              className="cursor-pointer rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1 text-xs font-medium text-[var(--text-primary)]"
            >
              Privacy Gate
            </button>
            <button
              type="button"
              onClick={() => onNavigate("crosswalk")}
              className="cursor-pointer rounded bg-[var(--text-primary)] px-2.5 py-1 text-xs font-medium text-[var(--surface)]"
            >
              Ver matriz
            </button>
          </div>
        </div>
        <div className="mt-2.5 grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-5">
          {(analytics?.framework_scores ?? []).map((fw) => (
            <button
              key={fw.framework}
              type="button"
              onClick={() => onNavigate("crosswalk")}
              className="card-interactive cursor-pointer rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-2 text-left hover:border-[var(--text-primary)]/40"
            >
              <p className="truncate text-[10px] font-medium uppercase tracking-wide text-[var(--text-secondary)]">
                {fw.label}
              </p>
              <p className="mt-0.5 font-heading text-base font-bold tabular-nums text-[var(--text-primary)]">
                <AnimatedNumber value={fw.coverage_pct} format={(v) => `${v.toFixed(1)}%`} />
              </p>
              <div className="mt-1 h-1.5 w-full overflow-hidden rounded bg-[var(--border)]">
                <div
                  className="h-full bg-[var(--text-primary)]"
                  style={{ width: `${Math.min(100, fw.coverage_pct)}%` }}
                />
              </div>
            </button>
          ))}
        </div>
      </section>

      <DeadlineRadarCard onNavigate={onNavigate} />

      <section className="rounded border border-[var(--border)] bg-[var(--surface)]">
        <div className="border-b border-[var(--border)] px-3.5 py-2">
          <h3 className="font-heading text-xs font-bold text-[var(--text-primary)]">
            Cuellos de botella por departamento
          </h3>
          <p className="text-[11px] text-[var(--text-secondary)]">
            Marcados automáticamente si acumulan vencidas o tiempo medio de resolución superior a 20 días.
          </p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[var(--border)] bg-[var(--bg)] text-[10px] font-medium uppercase tracking-wide text-[var(--text-secondary)]">
                <th className="px-3 py-1.5">Departamento</th>
                <th className="px-3 py-1.5 text-right">Total</th>
                <th className="px-3 py-1.5 text-right">Abiertas</th>
                <th className="px-3 py-1.5 text-right">Vencidas</th>
                <th className="px-3 py-1.5 text-right">Prorrogadas</th>
                <th className="px-3 py-1.5 text-right">TM resolución</th>
                <th className="px-3 py-1.5 text-right">SLA</th>
                <th className="px-3 py-1.5">Estado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border)]">
              {!analytics || analytics.department_bottlenecks.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-3 py-4 text-center text-[var(--text-secondary)]">
                    No hay métricas por departamento todavía.
                  </td>
                </tr>
              ) : (
                analytics.department_bottlenecks.map((row) => (
                  <tr key={row.department} className="hover:bg-[var(--bg)]/60">
                    <td className="px-3 py-1.5 font-medium text-[var(--text-primary)]">
                      {row.department}
                    </td>
                    <td className="px-3 py-1.5 text-right tabular-nums">{row.total_requests}</td>
                    <td className="px-3 py-1.5 text-right tabular-nums">{row.open_requests}</td>
                    <td className="px-3 py-1.5 text-right tabular-nums">{row.overdue_count}</td>
                    <td className="px-3 py-1.5 text-right tabular-nums">{row.extended_count}</td>
                    <td className="px-3 py-1.5 text-right tabular-nums">
                      {row.avg_resolution_days === null ? "—" : `${row.avg_resolution_days.toFixed(1)}d`}
                    </td>
                    <td className="px-3 py-1.5 text-right tabular-nums">
                      {row.sla_compliance_pct.toFixed(1)}%
                    </td>
                    <td className="px-3 py-1.5">
                      {row.is_bottleneck ? (
                        <div className="flex flex-wrap items-center gap-1.5">
                          <StatusBadge tone="critical">
                            <Warning size={12} aria-hidden="true" />
                            Cuello de botella
                          </StatusBadge>
                          <AlertGuidePopover guideId="bottleneck" />
                          <button
                            type="button"
                            onClick={() => {
                              const mail = buildBottleneckFollowupEmail({
                                department: row.department,
                                overdueCount: row.overdue_count,
                                openCount: row.open_requests,
                              });
                              void navigator.clipboard?.writeText(mail);
                              onNotify?.(`Correo de seguimiento copiado (${row.department}).`);
                            }}
                            className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-1.5 py-0.5 text-[10px] font-medium text-[var(--text-primary)] hover:bg-[var(--surface)]"
                          >
                            <EnvelopeSimple size={11} aria-hidden="true" />
                            Copiar correo
                          </button>
                        </div>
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
    </div>
  );
}
