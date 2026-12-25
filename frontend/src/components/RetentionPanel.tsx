import { useMemo, useState } from "react";
import { DownloadSimple } from "@phosphor-icons/react";

import {
  downloadRetentionCertificatePdf,
  downloadRetentionExport,
} from "../api/retentionClient";
import type {
  RetentionCertificateCreate,
  RetentionCertType,
  RetentionScheduleInput,
  RetentionScheduleItem,
} from "../types/retention";
import type { CapaFormPrefill } from "./CapaFormModal";
import { RetentionModal } from "./RetentionModal";
import { StatusBadge } from "./StatusBadge";

interface RetentionPanelProps {
  items: RetentionScheduleItem[];
  loading: boolean;
  onSaveSchedule: (activityId: string, payload: RetentionScheduleInput) => Promise<void>;
  onEmitCertificate: (activityId: string, payload: RetentionCertificateCreate) => Promise<string>;
  onCreateCapa?: (prefill: CapaFormPrefill) => void;
}

const STATE_LABEL = {
  active: "Activo",
  blocked_art32: "Bloqueado Art. 32",
  suppressed_archived: "Suprimido",
} as const;

const ALERT_META = {
  on_track: { label: "En plazo", tone: "ok" },
  block_due_soon: { label: "Bloqueo próx.", tone: "warning" },
  block_overdue: { label: "Bloqueo vencido", tone: "critical" },
  deletion_due_soon: { label: "Supresión próx.", tone: "warning" },
  deletion_overdue: { label: "Supresión vencida", tone: "critical" },
} as const;

export function RetentionPanel({
  items,
  loading,
  onSaveSchedule,
  onEmitCertificate,
  onCreateCapa,
}: RetentionPanelProps) {
  const [stateFilter, setStateFilter] = useState("");
  const [modal, setModal] = useState<{
    mode: "schedule" | "certificate";
    item: RetentionScheduleItem;
    certType?: RetentionCertType;
  } | null>(null);

  const stats = useMemo(() => {
    let configured = 0;
    let blockAlerts = 0;
    let blocked = 0;
    let deletionOverdue = 0;
    for (const it of items) {
      if (it.schedule) configured += 1;
      if (it.schedule?.lifecycle_state === "blocked_art32") blocked += 1;
      const st = it.evaluation?.alert_status;
      if (st === "block_due_soon" || st === "block_overdue") blockAlerts += 1;
      if (st === "deletion_overdue") deletionOverdue += 1;
    }
    return { configured, blockAlerts, blocked, deletionOverdue };
  }, [items]);

  const filtered = useMemo(() => {
    return items.filter((it) => {
      if (!stateFilter) return true;
      return (it.schedule?.lifecycle_state ?? "unconfigured") === stateFilter;
    });
  }, [items, stateFilter]);

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <div className="rounded border border-[var(--border)] bg-[var(--surface)] p-3">
          <p className="text-[11px] text-[var(--text-secondary)]">Con calendario</p>
          <p className="mt-1 font-heading text-xl font-bold tabular-nums">{stats.configured}</p>
        </div>
        <div className="rounded border border-[var(--border)] bg-[var(--surface)] p-3">
          <p className="text-[11px] text-[var(--text-secondary)]">Bloqueos próx./venc.</p>
          <p className="mt-1 font-heading text-xl font-bold tabular-nums text-[var(--warning)]">
            {stats.blockAlerts}
          </p>
        </div>
        <div className="rounded border border-[var(--border)] bg-[var(--surface)] p-3">
          <p className="text-[11px] text-[var(--text-secondary)]">Bloqueados Art. 32</p>
          <p className="mt-1 font-heading text-xl font-bold tabular-nums">{stats.blocked}</p>
        </div>
        <div className="rounded border border-[var(--border)] bg-[var(--surface)] p-3">
          <p className="text-[11px] text-[var(--text-secondary)]">Supresiones vencidas</p>
          <p className="mt-1 font-heading text-xl font-bold tabular-nums text-[var(--critical)]">
            {stats.deletionOverdue}
          </p>
        </div>
      </div>

      <section className="rounded border border-[var(--border)] bg-[var(--surface)]">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border)] p-3 text-xs">
          <select
            aria-label="Filtrar por estado de retención"
            value={stateFilter}
            onChange={(e) => setStateFilter(e.target.value)}
            className="rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-xs"
          >
            <option value="">Todos los estados</option>
            <option value="active">Activo</option>
            <option value="blocked_art32">Bloqueado Art. 32</option>
            <option value="suppressed_archived">Suprimido</option>
            <option value="unconfigured">Sin configurar</option>
          </select>
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={() => void downloadRetentionExport("csv")}
              className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-xs"
            >
              <DownloadSimple size={13} aria-hidden="true" /> CSV
            </button>
            <button
              type="button"
              onClick={() => void downloadRetentionExport("pdf")}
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
                <th className="px-3 py-2">RAT</th>
                <th className="px-3 py-2">Estado</th>
                <th className="px-3 py-2">Fase 1: Bloqueo</th>
                <th className="px-3 py-2">Fase 2: Supresión</th>
                <th className="px-3 py-2">Alerta</th>
                <th className="px-3 py-2 text-right">Acciones</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border)]">
              {loading ? (
                <tr>
                  <td colSpan={6} className="px-3 py-6 text-center text-[var(--text-secondary)]">
                    Cargando calendario de retención...
                  </td>
                </tr>
              ) : (
                filtered.map((item) => {
                  const st = item.schedule?.lifecycle_state;
                  const ev = item.evaluation;
                  const meta = ev ? ALERT_META[ev.alert_status] : null;
                  return (
                    <tr key={item.activity_id} className="hover:bg-[var(--bg)]/60">
                      <td className="px-3 py-2">
                        <p className="font-mono font-semibold text-[var(--text-primary)]">{item.activity_id}</p>
                        <p className="max-w-[200px] truncate text-[11px] text-[var(--text-secondary)]">
                          {item.activity_name}
                        </p>
                      </td>
                      <td className="whitespace-nowrap px-3 py-2">
                        <StatusBadge tone={st === "blocked_art32" ? "accent" : st === "suppressed_archived" ? "ok" : "neutral"}>
                          {st ? STATE_LABEL[st] : "Sin config."}
                        </StatusBadge>
                      </td>
                      <td className="whitespace-nowrap px-3 py-2 font-mono text-[11px] tabular-nums">
                        {(item.schedule?.next_block_review_utc ?? "—").slice(0, 10)}
                      </td>
                      <td className="whitespace-nowrap px-3 py-2 font-mono text-[11px] tabular-nums">
                        {(item.schedule?.scheduled_deletion_utc ?? "—").slice(0, 10)}
                        {item.schedule && (
                          <span className="ml-1 text-[var(--text-secondary)]">
                            ({item.schedule.prescription_years}a)
                          </span>
                        )}
                      </td>
                      <td className="whitespace-nowrap px-3 py-2">
                        {meta ? (
                          <StatusBadge tone={meta.tone}>{meta.label}</StatusBadge>
                        ) : (
                          <span className="text-[var(--text-secondary)]">—</span>
                        )}
                      </td>
                      <td className="whitespace-nowrap px-3 py-2 text-right">
                        <div className="inline-flex items-center gap-1">
                          <button
                            type="button"
                            onClick={() => setModal({ mode: "schedule", item })}
                            className="cursor-pointer rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-0.5 text-[11px]"
                          >
                            Config.
                          </button>
                          {st !== "suppressed_archived" && (
                            <button
                              type="button"
                              onClick={() =>
                                setModal({
                                  mode: "certificate",
                                  item,
                                  certType: st === "blocked_art32" ? "definitive_deletion" : "block_art32",
                                })
                              }
                              className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-2 py-0.5 text-[11px] text-[var(--surface)]"
                            >
                              {st === "blocked_art32" ? "Acta Supresión" : "Acta Bloqueo"}
                            </button>
                          )}
                          {item.latest_certificate && (
                            <button
                              type="button"
                              onClick={() =>
                                void downloadRetentionCertificatePdf(item.latest_certificate!.cert_id)
                              }
                              className="cursor-pointer rounded border border-[var(--border)] bg-[var(--bg)] px-1.5 py-0.5 text-[11px]"
                              title={`Descargar ${item.latest_certificate.cert_id}.pdf`}
                            >
                              PDF
                            </button>
                          )}
                          {onCreateCapa && ev?.severity === "critical" && (
                            <button
                              type="button"
                              onClick={() =>
                                onCreateCapa({
                                  source_module: "retention",
                                  source_entity_id: item.activity_id,
                                  title: `Ejecutar hito de retención Art. 32 en ${item.activity_name}`,
                                  severity: "critical",
                                  owner_role: "Legal",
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

      <RetentionModal
        mode={modal?.mode ?? "schedule"}
        item={modal?.item ?? null}
        certType={modal?.certType}
        onClose={() => setModal(null)}
        onSaveSchedule={onSaveSchedule}
        onEmitCertificate={async (activityId, payload) => {
          const certId = await onEmitCertificate(activityId, payload);
          await downloadRetentionCertificatePdf(certId);
        }}
      />
    </div>
  );
}
