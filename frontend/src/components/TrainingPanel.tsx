import { useMemo, useState } from "react";
import { DownloadSimple, EnvelopeSimple } from "@phosphor-icons/react";

import { downloadTrainingExport } from "../api/trainingClient";
import type { TrainingItem, TrainingScope, TrainingSessionRecord } from "../types/training";
import { buildTrainingFollowupEmail } from "../utils/followupEmails";
import { AlertGuidePopover } from "./AlertGuidePopover";
import type { CapaFormPrefill } from "./CapaFormModal";
import { StatusBadge } from "./StatusBadge";

interface TrainingPanelProps {
  items: TrainingItem[];
  loading: boolean;
  onEdit: (session: TrainingSessionRecord) => void;
  onCreateCapa?: (prefill: CapaFormPrefill) => void;
  onNotify?: (message: string) => void;
}

const SCOPE_LABEL: Record<TrainingScope, string> = {
  rgpd_lopdgdd: "RGPD / LOPDGDD",
  ciberseguridad_phishing: "Ciberseguridad",
  ens_iso27001: "ENS / ISO 27001",
  eu_ai_act: "EU AI Act",
  canal_etico: "Canal Ético",
};

const STATUS_META = {
  valid: { label: "Vigente", tone: "ok" },
  renewal_due_soon: { label: "Próx. renovación", tone: "warning" },
  expired: { label: "Caducada", tone: "critical" },
} as const;

export function TrainingPanel({ items, loading, onEdit, onCreateCapa, onNotify }: TrainingPanelProps) {
  const [scopeFilter, setScopeFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");

  const stats = useMemo(() => {
    const total = items.length;
    const avg =
      total > 0
        ? items.reduce((acc, i) => acc + i.session.completion_rate_pct, 0) / total
        : 0;
    const dueSoon = items.filter((i) => i.evaluation.status === "renewal_due_soon").length;
    const expired = items.filter((i) => i.evaluation.status === "expired").length;
    return { total, avg, dueSoon, expired };
  }, [items]);

  const filtered = useMemo(() => {
    return items.filter((i) => {
      if (scopeFilter && i.session.regulatory_scope !== scopeFilter) return false;
      if (statusFilter && i.evaluation.status !== statusFilter) return false;
      return true;
    });
  }, [items, scopeFilter, statusFilter]);

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <div className="rounded border border-[var(--border)] bg-[var(--surface)] p-3">
          <p className="text-[11px] text-[var(--text-secondary)]">Sesiones</p>
          <p className="mt-1 font-heading text-xl font-bold tabular-nums">{stats.total}</p>
        </div>
        <div className="rounded border border-[var(--border)] bg-[var(--surface)] p-3">
          <p className="text-[11px] text-[var(--text-secondary)]">Cobertura media</p>
          <p className="mt-1 font-heading text-xl font-bold tabular-nums">{stats.avg.toFixed(1)}%</p>
        </div>
        <div className="rounded border border-[var(--border)] bg-[var(--surface)] p-3">
          <p className="text-[11px] text-[var(--text-secondary)]">Próx. renovación</p>
          <p className="mt-1 font-heading text-xl font-bold tabular-nums text-[var(--warning)]">
            {stats.dueSoon}
          </p>
        </div>
        <div className="rounded border border-[var(--border)] bg-[var(--surface)] p-3">
          <p className="text-[11px] text-[var(--text-secondary)]">Caducadas</p>
          <p className="mt-1 font-heading text-xl font-bold tabular-nums text-[var(--critical)]">
            {stats.expired}
          </p>
        </div>
      </div>

      <section className="rounded border border-[var(--border)] bg-[var(--surface)]">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border)] p-3 text-xs">
          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Filtrar por ámbito"
              value={scopeFilter}
              onChange={(e) => setScopeFilter(e.target.value)}
              className="rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-xs"
            >
              <option value="">Todos los ámbitos</option>
              <option value="rgpd_lopdgdd">RGPD / LOPDGDD</option>
              <option value="ciberseguridad_phishing">Ciberseguridad</option>
              <option value="ens_iso27001">ENS / ISO 27001</option>
              <option value="eu_ai_act">EU AI Act</option>
              <option value="canal_etico">Canal Ético</option>
            </select>
            <select
              aria-label="Filtrar por estado"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-xs"
            >
              <option value="">Todos los estados</option>
              <option value="valid">Vigente</option>
              <option value="renewal_due_soon">Próx. renovación</option>
              <option value="expired">Caducada</option>
            </select>
          </div>
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={() => void downloadTrainingExport("csv")}
              className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-xs"
            >
              <DownloadSimple size={13} aria-hidden="true" /> CSV
            </button>
            <button
              type="button"
              onClick={() => void downloadTrainingExport("pdf")}
              className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-xs"
            >
              <DownloadSimple size={13} aria-hidden="true" /> PDF
            </button>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[var(--border)] bg-[var(--bg)] text-[11px] uppercase tracking-wider text-[var(--text-secondary)]">
              <tr>
                <th className="px-3 py-2">ID</th>
                <th className="px-3 py-2">Sesión / Colectivo</th>
                <th className="px-3 py-2">Ámbito</th>
                <th className="px-3 py-2">Renovación</th>
                <th className="px-3 py-2">Cobertura</th>
                <th className="px-3 py-2">Estado</th>
                <th className="px-3 py-2 text-right">Acciones</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border)]">
              {loading ? (
                <tr>
                  <td colSpan={7} className="px-3 py-6 text-center text-[var(--text-secondary)]">
                    Cargando sesiones de formación...
                  </td>
                </tr>
              ) : filtered.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-3 py-6 text-center text-[var(--text-secondary)]">
                    No hay sesiones registradas.
                  </td>
                </tr>
              ) : (
                filtered.map(({ session, evaluation }) => {
                  const pct = session.completion_rate_pct;
                  const meta = STATUS_META[evaluation.status];
                  return (
                    <tr key={session.session_id} className="hover:bg-[var(--bg)]/60">
                      <td className="whitespace-nowrap px-3 py-2 font-mono font-semibold tabular-nums">
                        {session.session_id}
                      </td>
                      <td className="px-3 py-2">
                        <p className="font-medium text-[var(--text-primary)]">{session.title}</p>
                        <p className="text-[11px] text-[var(--text-secondary)]">
                          {session.target_group}
                          {session.evidence_reference ? ` · ${session.evidence_reference}` : ""}
                        </p>
                      </td>
                      <td className="whitespace-nowrap px-3 py-2 text-[var(--text-secondary)]">
                        {SCOPE_LABEL[session.regulatory_scope]}
                      </td>
                      <td className="whitespace-nowrap px-3 py-2 font-mono text-[11px] tabular-nums">
                        {(session.next_renewal_utc ?? "—").slice(0, 10)}
                      </td>
                      <td className="whitespace-nowrap px-3 py-2">
                        <div className="flex items-center gap-2">
                          <div className="h-1.5 w-16 overflow-hidden rounded bg-[var(--border)]">
                            <div
                              className={`h-full ${
                                evaluation.low_completion_warning ? "bg-[var(--warning)]" : "bg-[var(--ok)]"
                              }`}
                              style={{ width: `${Math.min(100, pct)}%` }}
                            />
                          </div>
                          <span className="font-mono text-[11px] tabular-nums">
                            {pct.toFixed(1)}%
                          </span>
                        </div>
                      </td>
                      <td className="whitespace-nowrap px-3 py-2">
                        <div className="inline-flex items-center gap-1">
                          <StatusBadge tone={meta.tone}>{meta.label}</StatusBadge>
                          {(evaluation.status === "expired" || evaluation.low_completion_warning) && (
                            <AlertGuidePopover guideId="training_expired" />
                          )}
                        </div>
                      </td>
                      <td className="whitespace-nowrap px-3 py-2 text-right">
                        <div className="inline-flex items-center gap-1">
                          {evaluation.status !== "valid" && (
                            <button
                              type="button"
                              onClick={() => {
                                const mail = buildTrainingFollowupEmail({
                                  sessionId: session.session_id,
                                  title: session.title,
                                  targetGroup: session.target_group,
                                  nextRenewalUtc: session.next_renewal_utc ?? "pendiente",
                                });
                                void navigator.clipboard?.writeText(mail);
                                onNotify?.(`Correo de seguimiento copiado (${session.session_id}).`);
                              }}
                              className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-1.5 py-0.5 text-[11px]"
                            >
                              <EnvelopeSimple size={11} aria-hidden="true" />
                              Copiar correo
                            </button>
                          )}
                          <button
                            type="button"
                            onClick={() => onEdit(session)}
                            className="cursor-pointer rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-0.5 text-[11px]"
                          >
                            Editar
                          </button>
                          {onCreateCapa &&
                            (evaluation.status === "expired" || evaluation.low_completion_warning) && (
                              <button
                                type="button"
                                onClick={() =>
                                  onCreateCapa({
                                    source_module: "training",
                                    source_entity_id: session.session_id,
                                    title: `Renovar formación ${session.title}`,
                                    severity: evaluation.status === "expired" ? "critical" : "medium",
                                    owner_role: "DPO",
                                  })
                                }
                                className="cursor-pointer rounded border border-[var(--critical)] px-1.5 py-0.5 text-[11px] text-[var(--critical)]"
                              >
                                CAPA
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
