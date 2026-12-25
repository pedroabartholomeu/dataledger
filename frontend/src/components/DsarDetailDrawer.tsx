import { useCallback, useEffect, useState, type FormEvent } from "react";
import { DownloadSimple, FileText, Warning, X } from "@phosphor-icons/react";

import {
  addDsarEvent,
  downloadDsarExport,
  generateDsarDraft,
  getDsarDetail,
} from "../api/dsarClient";
import type { DSARDetail, DSARDraftResponse } from "../types/dsar";
import type { ExportFormat } from "../types/rat";
import {
  formatDaysRemaining,
  IDENTITY_LABELS,
  RIGHT_LABELS,
  SLA_LABELS,
  SLA_TONES,
  STATUS_LABELS,
} from "../utils/dsarMetrics";
import { StatusBadge } from "./StatusBadge";

interface DsarDetailDrawerProps {
  requestId: string | null;
  onClose: () => void;
  onEventAdded: () => Promise<void>;
}

const EXPORT_FORMATS: { format: ExportFormat; label: string }[] = [
  { format: "pdf", label: "PDF" },
  { format: "csv", label: "CSV" },
  { format: "markdown", label: "MD" },
  { format: "json", label: "JSON" },
];

export function DsarDetailDrawer({ requestId, onClose, onEventAdded }: DsarDetailDrawerProps) {
  const [detail, setDetail] = useState<DSARDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [exportingFormat, setExportingFormat] = useState<ExportFormat | null>(null);

  const [draft, setDraft] = useState<DSARDraftResponse | null>(null);
  const [draftLoading, setDraftLoading] = useState(false);

  const [actor, setActor] = useState("DPO Interno");
  const [action, setAction] = useState("Seguimiento");
  const [note, setNote] = useState("");
  const [submittingEvent, setSubmittingEvent] = useState(false);
  const [eventError, setEventError] = useState<string | null>(null);

  const loadDetail = useCallback(async (id: string) => {
    setLoading(true);
    setError(null);
    setDraft(null);
    try {
      const res = await getDsarDetail(id);
      setDetail(res.data);
    } catch (err) {
      setDetail(null);
      setError(err instanceof Error ? err.message : "No se pudo cargar el detalle DSAR.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!requestId) {
      setDetail(null);
      setDraft(null);
      setError(null);
      return;
    }
    void loadDetail(requestId);
  }, [requestId, loadDetail]);

  useEffect(() => {
    if (!requestId) {
      return;
    }
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [requestId, onClose]);

  if (!requestId) {
    return null;
  }

  const handleExport = async (format: ExportFormat) => {
    setExportingFormat(format);
    setError(null);
    try {
      await downloadDsarExport(requestId, format);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al exportar la solicitud DSAR.");
    } finally {
      setExportingFormat(null);
    }
  };

  const handleGenerateDraft = async () => {
    setDraftLoading(true);
    setError(null);
    try {
      const res = await generateDsarDraft(requestId);
      setDraft(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo generar el borrador.");
    } finally {
      setDraftLoading(false);
    }
  };

  const handleAddEvent = async (e: FormEvent) => {
    e.preventDefault();
    setEventError(null);
    if (note.trim().length < 10) {
      setEventError("La nota de auditoría debe tener al menos 10 caracteres.");
      return;
    }
    setSubmittingEvent(true);
    try {
      await addDsarEvent(requestId, {
        event_id: `EVT-${Date.now()}`,
        request_id: requestId,
        actor: actor.trim() || "DPO Interno",
        action: action.trim() || "Seguimiento",
        note: note.trim(),
      });
      setNote("");
      await loadDetail(requestId);
      await onEventAdded();
    } catch (err) {
      setEventError(err instanceof Error ? err.message : "No se pudo registrar el evento.");
    } finally {
      setSubmittingEvent(false);
    }
  };

  return (
    <div className="fixed inset-0 z-40 flex justify-end bg-black/40" role="dialog" aria-modal="true">
      <div className="flex h-full w-full max-w-2xl flex-col border-l border-[var(--border)] bg-[var(--surface)]">
        <div className="flex items-start justify-between gap-3 border-b border-[var(--border)] px-5 py-4">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="font-mono text-base font-bold text-[var(--text-primary)]">
                {requestId}
              </h2>
              {detail && (
                <StatusBadge tone={SLA_TONES[detail.evaluation.sla_status]}>
                  {SLA_LABELS[detail.evaluation.sla_status]}
                </StatusBadge>
              )}
            </div>
            {detail && (
              <p className="mt-0.5 text-xs text-[var(--text-secondary)]">
                {RIGHT_LABELS[detail.request.right_type]} · {detail.request.requester_ref} ·{" "}
                {detail.request.department_assigned}
              </p>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar detalle DSAR"
            className="cursor-pointer rounded border border-[var(--border)] p-1.5 text-[var(--text-primary)] hover:bg-[var(--bg)]"
          >
            <X size={16} aria-hidden="true" />
          </button>
        </div>

        <div className="flex-1 space-y-5 overflow-y-auto px-5 py-4">
          {loading && <p className="text-xs text-[var(--text-secondary)]">Cargando detalle...</p>}
          {error && (
            <div className="rounded border border-[var(--critical)]/40 bg-[var(--critical)]/10 px-3 py-2 text-xs text-[var(--critical)]">
              {error}
            </div>
          )}

          {detail && (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="inline-flex items-center rounded border border-[var(--border)] bg-[var(--bg)] p-0.5">
                  <span className="inline-flex items-center gap-1 px-2 text-xs text-[var(--text-secondary)]">
                    <DownloadSimple size={14} aria-hidden="true" />
                    Exportar
                  </span>
                  {EXPORT_FORMATS.map(({ format, label }) => (
                    <button
                      key={format}
                      type="button"
                      disabled={exportingFormat !== null}
                      onClick={() => void handleExport(format)}
                      className="cursor-pointer rounded px-2.5 py-1 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--surface)] disabled:opacity-50"
                    >
                      {exportingFormat === format ? "..." : label}
                    </button>
                  ))}
                </div>

                <button
                  type="button"
                  disabled={draftLoading}
                  onClick={() => void handleGenerateDraft()}
                  className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
                >
                  <FileText size={14} aria-hidden="true" />
                  {draftLoading ? "Generando..." : "Borrador contestación"}
                </button>
              </div>

              <section className="grid grid-cols-2 gap-3 rounded border border-[var(--border)] bg-[var(--bg)] p-3 text-xs sm:grid-cols-3">
                <div>
                  <span className="text-[var(--text-secondary)]">Estado</span>
                  <div className="mt-0.5 font-medium text-[var(--text-primary)]">
                    {STATUS_LABELS[detail.request.status]}
                  </div>
                </div>
                <div>
                  <span className="text-[var(--text-secondary)]">Identidad (Art. 12.6)</span>
                  <div className="mt-0.5 font-medium text-[var(--text-primary)]">
                    {IDENTITY_LABELS[detail.request.identity_status]}
                  </div>
                </div>
                <div>
                  <span className="text-[var(--text-secondary)]">Recibida</span>
                  <div className="mt-0.5 tabular-nums font-medium text-[var(--text-primary)]">
                    {detail.request.received_at}
                  </div>
                </div>
                <div>
                  <span className="text-[var(--text-secondary)]">Vencimiento base</span>
                  <div className="mt-0.5 tabular-nums font-medium text-[var(--text-primary)]">
                    {detail.evaluation.base_due_date}
                  </div>
                </div>
                <div>
                  <span className="text-[var(--text-secondary)]">Vencimiento efectivo</span>
                  <div className="mt-0.5 tabular-nums font-medium text-[var(--text-primary)]">
                    {detail.evaluation.effective_due_date}
                  </div>
                </div>
                <div>
                  <span className="text-[var(--text-secondary)]">Margen SLA</span>
                  <div className="mt-0.5 tabular-nums font-medium text-[var(--text-primary)]">
                    {formatDaysRemaining(detail.evaluation)}
                  </div>
                </div>
                <div className="col-span-2 border-t border-[var(--border)] pt-2 text-[var(--text-secondary)] sm:col-span-3">
                  {detail.evaluation.legal_basis_note}
                </div>
              </section>

              {detail.alerts.length > 0 && (
                <section className="space-y-2">
                  <h3 className="text-xs font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
                    Alertas deterministas ({detail.alerts.length})
                  </h3>
                  {detail.alerts.map((alert) => (
                    <div
                      key={`${alert.rule_triggered}-${alert.legal_ref}`}
                      className="rounded border border-[var(--warning)]/40 bg-[var(--warning)]/10 p-3 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="inline-flex items-center gap-1.5 font-mono font-semibold text-[var(--text-primary)]">
                          <Warning size={14} aria-hidden="true" />
                          {alert.rule_triggered}
                        </span>
                        <StatusBadge tone={alert.severity === "critical" ? "critical" : "warning"}>
                          {alert.legal_ref}
                        </StatusBadge>
                      </div>
                      <p className="mt-1 text-[var(--text-primary)]">{alert.explanation}</p>
                    </div>
                  ))}
                </section>
              )}

              {draft && (
                <section className="rounded border border-[var(--border)] bg-[var(--bg)] p-3">
                  <div className="mb-2 flex items-center justify-between gap-2">
                    <h3 className="text-xs font-semibold text-[var(--text-primary)]">
                      Borrador de contestación
                    </h3>
                    <StatusBadge tone={draft.source === "local_ollama" ? "accent" : "neutral"}>
                      {draft.source === "local_ollama" ? "Ollama local" : "Determinista"}
                    </StatusBadge>
                  </div>
                  <pre className="whitespace-pre-wrap font-mono text-[11px] leading-relaxed text-[var(--text-primary)]">
                    {draft.draft}
                  </pre>
                </section>
              )}

              <section className="space-y-3">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
                  Histórico append-only ({detail.events.length})
                </h3>
                {detail.events.length === 0 ? (
                  <p className="text-xs text-[var(--text-secondary)]">
                    Sin eventos registrados todavía.
                  </p>
                ) : (
                  <ul className="space-y-2">
                    {detail.events.map((evt) => (
                      <li
                        key={evt.event_id}
                        className="rounded border border-[var(--border)] bg-[var(--bg)] p-2.5 text-xs"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-medium text-[var(--text-primary)]">
                            {evt.action} · {evt.actor}
                          </span>
                          <span className="font-mono text-[11px] tabular-nums text-[var(--text-secondary)]">
                            {evt.event_at_utc ? evt.event_at_utc.slice(0, 19).replace("T", " ") : ""}
                          </span>
                        </div>
                        <p className="mt-1 text-[var(--text-secondary)]">{evt.note}</p>
                      </li>
                    ))}
                  </ul>
                )}

                <form
                  onSubmit={(e) => void handleAddEvent(e)}
                  className="space-y-2.5 rounded border border-[var(--border)] bg-[var(--bg)] p-3"
                >
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    <input
                      type="text"
                      value={actor}
                      onChange={(e) => setActor(e.target.value)}
                      placeholder="Responsable"
                      className="rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-xs text-[var(--text-primary)]"
                    />
                    <input
                      type="text"
                      value={action}
                      onChange={(e) => setAction(e.target.value)}
                      placeholder="Acción (ej. Prórroga notificada)"
                      className="rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-xs text-[var(--text-primary)]"
                    />
                  </div>
                  <textarea
                    rows={2}
                    value={note}
                    onChange={(e) => setNote(e.target.value)}
                    placeholder="Nota de auditoría (mínimo 10 caracteres, sin PII real)"
                    className="w-full rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-xs text-[var(--text-primary)]"
                  />
                  {eventError && <p className="text-xs text-[var(--critical)]">{eventError}</p>}
                  <button
                    type="submit"
                    disabled={submittingEvent}
                    className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
                  >
                    {submittingEvent ? "Registrando..." : "Registrar evento"}
                  </button>
                </form>
              </section>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
