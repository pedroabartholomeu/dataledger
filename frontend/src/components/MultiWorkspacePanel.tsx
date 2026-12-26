import { useCallback, useEffect, useState } from "react";
import { ArrowRight, Buildings, CheckCircle, Globe, ShieldWarning } from "@phosphor-icons/react";

import { fetchWorkspacesOverview } from "../api/workspacesClient";
import type { MultiWorkspaceOverviewResponse, WorkspaceOverviewRow } from "../types/workspaces";
import { AnimatedNumber } from "./AnimatedNumber";
import { StatusBadge } from "./StatusBadge";

interface MultiWorkspacePanelProps {
  activeWorkspace: string;
  onSelectWorkspace: (name: string) => Promise<void>;
}

export function MultiWorkspacePanel({
  activeWorkspace,
  onSelectWorkspace,
}: MultiWorkspacePanelProps) {
  const [overview, setOverview] = useState<MultiWorkspaceOverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [switching, setSwitching] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchWorkspacesOverview();
      setOverview(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo cargar la Vista Multi-Empresa.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load, activeWorkspace]);

  const handleRowClick = async (row: WorkspaceOverviewRow) => {
    setSwitching(row.name);
    try {
      await onSelectWorkspace(row.name);
    } finally {
      setSwitching(null);
    }
  };

  return (
    <div className="space-y-4">
      <section className="rounded border border-[var(--border)] bg-[var(--surface)] p-4">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--border)] pb-3">
          <div className="flex items-center gap-2">
            <Globe size={18} className="text-[var(--text-primary)]" aria-hidden="true" />
            <div>
              <h2 className="font-heading text-sm font-bold text-[var(--text-primary)]">
                Panel Multi-Workspace — Modo DPO Externo / Consultoría
              </h2>
              <p className="text-xs text-[var(--text-secondary)]">
                Visión ejecutiva consolidada de todos los entornos locales aislados. Haz clic en cualquier cliente para activar su workspace y abrir su Pulso Ejecutivo.
              </p>
            </div>
          </div>
          {overview && (
            <StatusBadge tone="neutral">
              {overview.client_workspaces_count} cliente(s) · {overview.total_workspaces} total
            </StatusBadge>
          )}
        </div>

        {overview && (
          <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div className="card-interactive rounded border border-[var(--border)] bg-[var(--bg)] p-3">
              <p className="text-[10px] font-semibold uppercase tracking-wider text-[var(--text-secondary)]">
                Workspaces monitorizados
              </p>
              <p className="mt-1 font-heading text-2xl font-bold tabular-nums text-[var(--text-primary)]">
                <AnimatedNumber value={overview.total_workspaces} />
              </p>
            </div>
            <div className="card-interactive rounded border border-[var(--border)] bg-[var(--bg)] p-3">
              <p className="text-[10px] font-semibold uppercase tracking-wider text-[var(--text-secondary)]">
                Cumplimiento medio
              </p>
              <p className="mt-1 font-heading text-2xl font-bold tabular-nums text-[var(--text-primary)]">
                <AnimatedNumber
                  value={overview.avg_client_compliance_pct}
                  format={(v) => `${v.toFixed(1)}%`}
                />
              </p>
            </div>
            <div className="card-interactive rounded border border-[var(--border)] bg-[var(--bg)] p-3">
              <p className="text-[10px] font-semibold uppercase tracking-wider text-[var(--text-secondary)]">
                Alertas críticas agregadas
              </p>
              <p className="mt-1 font-heading text-2xl font-bold tabular-nums text-[var(--critical)]">
                <AnimatedNumber value={overview.total_critical_alerts} />
              </p>
            </div>
          </div>
        )}

        {error && <p className="mt-2 text-xs text-[var(--critical)]">{error}</p>}
      </section>

      <section className="rounded border border-[var(--border)] bg-[var(--surface)]">
        {loading ? (
          <p className="p-6 text-center text-xs text-[var(--text-secondary)]">
            Consolidando workspaces locales...
          </p>
        ) : (
          <div className="max-h-[60vh] overflow-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead className="sticky top-0 z-10 border-b border-[var(--border)] bg-[var(--surface)] text-[10px] font-semibold uppercase tracking-wider text-[var(--text-secondary)]">
                <tr>
                  <th className="px-3 py-2.5">Workspace / Entidad</th>
                  <th className="px-3 py-2.5">Cumplimiento Global</th>
                  <th className="px-3 py-2.5">Alertas Críticas</th>
                  <th className="px-3 py-2.5">Cadena SHA-256</th>
                  <th className="px-3 py-2.5">Último Dossier AEPD</th>
                  <th className="px-3 py-2.5 text-right">Acción</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]">
                {(overview?.workspaces ?? []).map((row) => (
                  <tr
                    key={row.name}
                    onClick={() => void handleRowClick(row)}
                    className={`cursor-pointer transition-colors hover:bg-[var(--bg)]/80 ${
                      row.is_active ? "bg-[var(--bg)]/60" : ""
                    }`}
                  >
                    <td className="px-3 py-3">
                      <div className="flex items-center gap-2">
                        <Buildings size={15} className="shrink-0 text-[var(--text-secondary)]" aria-hidden="true" />
                        <span className="font-mono font-semibold text-[var(--text-primary)]">
                          {row.name}
                        </span>
                        {row.is_demo ? (
                          <span className="rounded border border-amber-500/45 bg-amber-500/15 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-amber-800 dark:text-amber-300">
                            ENTORNO DEMO
                          </span>
                        ) : (
                          <StatusBadge tone="neutral">Cliente</StatusBadge>
                        )}
                        {row.is_active && <StatusBadge tone="ok">Activo</StatusBadge>}
                      </div>
                      <p className="mt-0.5 text-[11px] text-[var(--text-secondary)]">
                        {row.rat_count} RAT · {row.vendors_count} proveedores
                      </p>
                    </td>
                    <td className="whitespace-nowrap px-3 py-3">
                      <div className="flex items-center gap-2">
                        <div className="h-1.5 w-20 overflow-hidden rounded-full bg-[var(--border)]">
                          <div
                            className="h-full bg-[var(--text-primary)]"
                            style={{ width: `${Math.min(100, row.overall_compliance_pct)}%` }}
                          />
                        </div>
                        <span className="font-mono font-semibold tabular-nums text-[var(--text-primary)]">
                          {row.overall_compliance_pct.toFixed(1)}%
                        </span>
                      </div>
                    </td>
                    <td className="px-3 py-3">
                      {row.critical_alerts_count === 0 ? (
                        <StatusBadge tone="ok">0 críticas</StatusBadge>
                      ) : (
                        <div className="space-y-0.5">
                          <StatusBadge tone="critical">
                            {row.critical_alerts_count} abiertas
                          </StatusBadge>
                          <p className="text-[10px] tabular-nums text-[var(--text-secondary)]">
                            DSAR: {row.alerts_breakdown.dsar_overdue} · SOC: {row.alerts_breakdown.incidents_urgent} · DPA: {row.alerts_breakdown.vendors_dpa_critical} · Art.32: {row.alerts_breakdown.retention_overdue} · Dict.: {row.alerts_breakdown.opinions_risk_assumed}
                          </p>
                        </div>
                      )}
                    </td>
                    <td className="whitespace-nowrap px-3 py-3">
                      {row.ledger_status === "valid" ? (
                        <span className="inline-flex items-center gap-1 text-[var(--ok)]">
                          <CheckCircle size={13} aria-hidden="true" />
                          Íntegra ({row.ledger_events_count})
                        </span>
                      ) : row.ledger_status === "empty" ? (
                        <StatusBadge tone="neutral">Sin eventos</StatusBadge>
                      ) : (
                        <span className="inline-flex items-center gap-1 font-semibold text-[var(--critical)]">
                          <ShieldWarning size={13} aria-hidden="true" />
                          Revisar
                        </span>
                      )}
                    </td>
                    <td className="whitespace-nowrap px-3 py-3 font-mono text-[11px] tabular-nums text-[var(--text-secondary)]">
                      {row.last_dossier_exported_at_utc
                        ? row.last_dossier_exported_at_utc.slice(0, 16).replace("T", " ") + " UTC"
                        : "Sin exportar"}
                    </td>
                    <td className="whitespace-nowrap px-3 py-3 text-right">
                      <span className="inline-flex items-center gap-1 text-xs font-medium text-[var(--text-primary)]">
                        {switching === row.name ? "Abriendo..." : "Abrir"}
                        <ArrowRight size={13} aria-hidden="true" />
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
