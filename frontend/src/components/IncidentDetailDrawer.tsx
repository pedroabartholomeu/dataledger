import { useEffect, useState, type FormEvent } from "react";
import { DownloadSimple, FileText, X } from "@phosphor-icons/react";

import {
  addIncidentDecision,
  downloadIncidentExport,
  generateIncidentDraft,
  getIncidentDetail,
} from "../api/incidentsClient";
import { ApiError } from "../api/ratClient";
import type {
  DeadlineStatus,
  DecisionRole,
  DraftSummaryResponse,
  IncidentDecisionRecord,
  IncidentDetail,
  RiskLevel,
} from "../types/incidents";
import type { ExportFormat } from "../types/rat";
import { formatRemainingHours } from "../utils/incidentMetrics";
import type { CapaFormPrefill } from "./CapaFormModal";
import { EvidenceVaultSection } from "./EvidenceVaultSection";
import { IncidentArt34Section } from "./IncidentArt34Section";
import { IncidentNotificationBlocksSection } from "./IncidentNotificationBlocksSection";
import { StatusBadge, type BadgeTone } from "./StatusBadge";

interface IncidentDetailDrawerProps {
  incidentId: string | null;
  onClose: () => void;
  onDecisionAdded: () => Promise<void>;
  onCreateCapa?: (prefill: CapaFormPrefill) => void;
}

const RISK_META: Record<RiskLevel, { label: string; tone: BadgeTone }> = {
  low: { label: "Bajo", tone: "ok" },
  medium: { label: "Medio", tone: "warning" },
  high: { label: "Alto", tone: "warning" },
  very_high: { label: "Muy alto", tone: "critical" },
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

export function IncidentDetailDrawer({
  incidentId,
  onClose,
  onDecisionAdded,
  onCreateCapa,
}: IncidentDetailDrawerProps) {
  const [detail, setDetail] = useState<IncidentDetail | null>(null);
  const [drawerTab, setDrawerTab] = useState<"triage" | "art34" | "mapping">("triage");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [draft, setDraft] = useState<DraftSummaryResponse | null>(null);
  const [draftLoading, setDraftLoading] = useState(false);
  const [exporting, setExporting] = useState<ExportFormat | null>(null);

  const [decidedBy, setDecidedBy] = useState("DPO Interno");
  const [role, setRole] = useState<DecisionRole>("Joint_SOC_DPO");
  const [notifyAepd, setNotifyAepd] = useState(false);
  const [notifyCsirt, setNotifyCsirt] = useState(false);
  const [notifySubjects, setNotifySubjects] = useState(false);
  const [phasedArt334, setPhasedArt334] = useState(false);
  const [rationale, setRationale] = useState("");
  const [savingDecision, setSavingDecision] = useState(false);
  const [decisionError, setDecisionError] = useState<string | null>(null);

  useEffect(() => {
    if (!incidentId) {
      setDetail(null);
      setDraft(null);
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError(null);
    setDecisionError(null);
    setDraft(null);
    setRationale("");

    getIncidentDetail(incidentId)
      .then((res) => {
        if (!cancelled) {
          setDetail(res.data);
          setNotifyAepd(res.data.risk_breakdown.risk_level !== "low" && res.data.ticket.affects_personal_data);
          setNotifyCsirt(res.data.ticket.entity_in_nis2_scope && res.data.ticket.is_significant_service_disruption);
          setNotifySubjects(
            res.data.risk_breakdown.risk_level === "high" ||
              res.data.risk_breakdown.risk_level === "very_high",
          );
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "No se pudo cargar el expediente.");
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [incidentId]);

  useEffect(() => {
    if (!incidentId) {
      return;
    }
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [incidentId, onClose]);

  if (!incidentId) {
    return null;
  }

  const handleExport = async (format: ExportFormat) => {
    setExporting(format);
    try {
      await downloadIncidentExport(incidentId, format);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo exportar el expediente.");
    } finally {
      setExporting(null);
    }
  };

  const handleGenerateDraft = async () => {
    setDraftLoading(true);
    setError(null);
    try {
      setDraft(await generateIncidentDraft(incidentId));
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo generar el borrador.");
    } finally {
      setDraftLoading(false);
    }
  };

  const handleSubmitDecision = async (event: FormEvent) => {
    event.preventDefault();
    if (!detail) {
      return;
    }
    setSavingDecision(true);
    setDecisionError(null);
    const payload: IncidentDecisionRecord = {
      decision_id: `DEC-${detail.ticket.incident_id}-${Date.now()}`,
      incident_id: detail.ticket.incident_id,
      decided_by: decidedBy.trim(),
      role,
      notify_aepd: notifyAepd,
      notify_csirt_nis2: notifyCsirt,
      notify_data_subjects: notifySubjects,
      phased_delivery_art33_4: phasedArt334,
      rationale: rationale.trim(),
      rules_version: detail.ticket.rules_version,
    };

    try {
      await addIncidentDecision(detail.ticket.incident_id, payload);
      const refreshed = await getIncidentDetail(detail.ticket.incident_id);
      setDetail(refreshed.data);
      setRationale("");
      await onDecisionAdded();
    } catch (err) {
      setDecisionError(err instanceof ApiError ? err.message : "No se pudo registrar la decisión.");
    } finally {
      setSavingDecision(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-40 flex justify-end bg-black/45"
      role="dialog"
      aria-modal="true"
      aria-label={`Expediente ${incidentId}`}
      onClick={onClose}
    >
      <aside
        className="flex h-full w-full max-w-3xl flex-col border-l border-[var(--border)] bg-[var(--surface)]"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[var(--border)] px-5 py-4">
          <div className="min-w-0">
            <p className="font-mono text-[11px] text-[var(--text-secondary)] tabular-nums">{incidentId}</p>
            <h2 className="font-heading text-lg font-bold text-[var(--text-primary)]">
              {detail?.ticket.title ?? "Cargando expediente..."}
            </h2>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="inline-flex items-center rounded border border-[var(--border)] bg-[var(--bg)] p-0.5">
              <span className="inline-flex items-center px-1.5 text-[var(--text-secondary)]">
                <DownloadSimple size={13} aria-hidden="true" />
              </span>
              {(["pdf", "csv", "markdown", "json"] as ExportFormat[]).map((fmt) => (
                <button
                  key={fmt}
                  type="button"
                  disabled={exporting !== null}
                  onClick={() => handleExport(fmt)}
                  className="cursor-pointer rounded px-2 py-1 text-[11px] font-medium text-[var(--text-primary)] uppercase hover:bg-[var(--surface)] disabled:opacity-50"
                >
                  {exporting === fmt ? "..." : fmt === "markdown" ? "MD" : fmt}
                </button>
              ))}
            </div>
            <button
              type="button"
              onClick={handleGenerateDraft}
              disabled={draftLoading}
              className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-[11px] font-medium text-[var(--text-primary)] hover:bg-[var(--surface)] disabled:opacity-50"
            >
              <FileText size={13} aria-hidden="true" />
              {draftLoading ? "Generando..." : "Borrador ejecutivo"}
            </button>
            {onCreateCapa && (
              <button
                type="button"
                onClick={() =>
                  onCreateCapa({
                    source_module: "incidents",
                    source_entity_id: incidentId,
                    title: `Acción correctiva del incidente ${incidentId}`,
                    severity: "high",
                    owner_role: "CISO",
                  })
                }
                className="cursor-pointer rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1 text-xs font-medium whitespace-nowrap text-[var(--text-primary)] hover:bg-[var(--surface)]"
              >
                Crear CAPA
              </button>
            )}
            <button
              type="button"
              onClick={onClose}
              aria-label="Cerrar expediente de incidente"
              className="inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded border border-[var(--border)] text-[var(--text-primary)] hover:bg-[var(--bg)]"
            >
              <X size={16} aria-hidden="true" />
            </button>
          </div>
        </div>

        <div className="flex gap-1 border-b border-[var(--border)] bg-[var(--bg)] px-5 py-2 text-xs">
          {(
            [
              ["triage", "Triaje SOC ↔ DPO"],
              ["art34", "Exención Art. 34.3.a"],
              ["mapping", "Sede AEPD / INCIBE 24h"],
            ] as const
          ).map(([id, label]) => (
            <button
              key={id}
              type="button"
              onClick={() => setDrawerTab(id)}
              className={`cursor-pointer rounded px-2.5 py-1 text-[11px] font-medium ${
                drawerTab === id
                  ? "bg-[var(--text-primary)] text-[var(--surface)]"
                  : "text-[var(--text-secondary)] hover:bg-[var(--surface)]"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="flex-1 space-y-6 overflow-y-auto px-5 py-4 text-xs">
          {drawerTab === "art34" ? (
            <IncidentArt34Section incidentId={incidentId} onUpdated={onDecisionAdded} />
          ) : drawerTab === "mapping" ? (
            <IncidentNotificationBlocksSection incidentId={incidentId} />
          ) : loading ? (
            <div className="space-y-3">
              {[1, 2, 3, 4].map((n) => (
                <div key={n} className="h-16 w-full animate-pulse rounded bg-[var(--border)]/60" />
              ))}
            </div>
          ) : error ? (
            <div className="rounded border border-[var(--critical)]/40 bg-[var(--critical)]/10 p-3 text-[var(--critical)]">
              {error}
            </div>
          ) : detail ? (
            <>
              {draft && (
                <section className="rounded border border-[var(--accent)]/40 bg-[var(--accent)]/5 p-3">
                  <div className="mb-2 flex items-center justify-between gap-2">
                    <span className="font-heading text-xs font-semibold text-[var(--text-primary)]">
                      Borrador ejecutivo (requiere validación humana)
                    </span>
                    <StatusBadge tone="accent">
                      {draft.source === "local_ollama" ? "Ollama local" : "Determinista"}
                    </StatusBadge>
                  </div>
                  <pre className="whitespace-pre-wrap font-sans text-[11px] leading-relaxed text-[var(--text-primary)]">
                    {draft.draft}
                  </pre>
                </section>
              )}

              <section>
                <div className="flex items-center justify-between gap-2">
                  <h3 className="font-heading text-sm font-semibold text-[var(--text-primary)]">
                    1. Matriz de Riesgo Explicable ENISA / AEPD
                  </h3>
                  <StatusBadge tone={RISK_META[detail.risk_breakdown.risk_level].tone}>
                    {RISK_META[detail.risk_breakdown.risk_level].label}
                  </StatusBadge>
                </div>
                <div className="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-4">
                  {[
                    { label: "DPC", value: detail.risk_breakdown.dpc_score.toFixed(2) },
                    { label: "EI", value: detail.risk_breakdown.ei_score.toFixed(2) },
                    { label: "CB", value: detail.risk_breakdown.cb_score.toFixed(2) },
                    { label: "Score (DPC×EI+CB)", value: detail.risk_breakdown.total_score.toFixed(2) },
                  ].map((m) => (
                    <div key={m.label} className="rounded border border-[var(--border)] bg-[var(--bg)] px-3 py-2">
                      <p className="text-[10px] text-[var(--text-secondary)] uppercase">{m.label}</p>
                      <p className="font-heading text-lg font-bold text-[var(--text-primary)] tabular-nums">
                        {m.value}
                      </p>
                    </div>
                  ))}
                </div>
                <ul className="mt-2 list-disc space-y-1 pl-4 text-[11px] text-[var(--text-secondary)]">
                  {detail.risk_breakdown.factor_explanations.map((line, i) => (
                    <li key={i}>{line}</li>
                  ))}
                </ul>
              </section>

              <section>
                <h3 className="font-heading text-sm font-semibold text-[var(--text-primary)]">
                  2. Relojes Normativos Condicionales (24h CSIRT / 72h AEPD)
                </h3>
                <div className="mt-2 space-y-2">
                  {detail.deadlines.map((clock) => (
                    <div key={clock.clock_id} className="rounded border border-[var(--border)] bg-[var(--bg)] p-3">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-[11px] font-medium text-[var(--text-primary)]">
                            {clock.clock_id}
                          </span>
                          <span className="font-medium text-[var(--text-primary)]">{clock.obligation_name}</span>
                        </div>
                        <StatusBadge tone={CLOCK_TONE[clock.status]}>
                          <span className="tabular-nums">{formatRemainingHours(clock)}</span>
                        </StatusBadge>
                      </div>
                      <p className="mt-1 text-[11px] text-[var(--text-secondary)]">{clock.applicability_reason}</p>
                      {clock.extension_or_exception_note && (
                        <p className="mt-1 text-[11px] text-[var(--text-primary)]">
                          {clock.extension_or_exception_note}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              </section>

              <section>
                <h3 className="font-heading text-sm font-semibold text-[var(--text-primary)]">
                  3. Cruce Art. 32 con el RAT Oficial ({detail.rat_cross_checks.length})
                </h3>
                {detail.rat_cross_checks.length === 0 ? (
                  <p className="mt-2 rounded border border-[var(--border)] bg-[var(--bg)] p-3 text-[var(--text-secondary)]">
                    Sin tratamientos RAT vinculados.
                  </p>
                ) : (
                  <div className="mt-2 space-y-2">
                    {detail.rat_cross_checks.map((check) => (
                      <div key={check.rat_id} className="rounded border border-[var(--border)] bg-[var(--bg)] p-3">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="font-mono text-[11px] font-medium text-[var(--text-primary)]">
                            {check.rat_id} {check.rat_name ? `· ${check.rat_name}` : ""}
                          </span>
                          <StatusBadge
                            tone={!check.rat_found ? "critical" : check.missing_controls.length > 0 ? "warning" : "ok"}
                          >
                            {!check.rat_found
                              ? "No encontrado"
                              : check.missing_controls.length > 0
                                ? `${check.missing_controls.length} ausente(s)`
                                : "Sin brechas R-RAT-03/04"}
                          </StatusBadge>
                        </div>
                        <p className="mt-1 text-[11px] text-[var(--text-secondary)]">{check.note}</p>
                        {check.missing_controls.length > 0 && (
                          <p className="mt-1 font-mono text-[11px] text-[var(--text-primary)]">
                            Faltan: {check.missing_controls.join(", ")}
                          </p>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </section>

              <section>
                <h3 className="font-heading text-sm font-semibold text-[var(--text-primary)]">
                  4. Decisiones SOC / DPO (append-only · {detail.decisions.length})
                </h3>
                {detail.decisions.length > 0 && (
                  <div className="mt-2 space-y-2">
                    {detail.decisions.map((dec) => (
                      <div key={dec.decision_id} className="rounded border border-[var(--border)] p-3">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex items-center gap-2">
                            <StatusBadge tone="accent">{dec.role}</StatusBadge>
                            <span className="font-medium text-[var(--text-primary)]">{dec.decided_by}</span>
                          </div>
                          <span className="font-mono text-[11px] text-[var(--text-secondary)] tabular-nums">
                            {dec.decided_at_utc ? dec.decided_at_utc.slice(0, 19).replace("T", " ") : ""}
                          </span>
                        </div>
                        <p className="mt-1 text-[11px] text-[var(--text-secondary)]">
                          AEPD: {dec.notify_aepd ? "Sí" : "No"} · CSIRT NIS2: {dec.notify_csirt_nis2 ? "Sí" : "No"} ·
                          Afectados: {dec.notify_data_subjects ? "Sí" : "No"} · Fases Art. 33.4:{" "}
                          {dec.phased_delivery_art33_4 ? "Sí" : "No"}
                        </p>
                        <p className="mt-1 text-[var(--text-primary)]">{dec.rationale}</p>
                      </div>
                    ))}
                  </div>
                )}

                <form onSubmit={handleSubmitDecision} className="mt-3 space-y-2.5 rounded border border-[var(--border)] bg-[var(--bg)] p-3">
                  {decisionError && (
                    <div className="rounded border border-[var(--critical)]/40 bg-[var(--critical)]/10 p-2 text-[var(--critical)]">
                      {decisionError}
                    </div>
                  )}
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    <input
                      type="text"
                      required
                      minLength={2}
                      value={decidedBy}
                      onChange={(e) => setDecidedBy(e.target.value)}
                      placeholder="Responsable"
                      className="rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-xs text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none"
                    />
                    <select
                      value={role}
                      onChange={(e) => setRole(e.target.value as DecisionRole)}
                      className="rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-xs text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none"
                    >
                      <option value="Joint_SOC_DPO">Conjunta SOC / DPO</option>
                      <option value="DPO">DPO</option>
                      <option value="CISO">CISO</option>
                    </select>
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <label className="flex cursor-pointer items-center gap-1.5">
                      <input type="checkbox" checked={notifyAepd} onChange={(e) => setNotifyAepd(e.target.checked)} />
                      <span>Notificar AEPD</span>
                    </label>
                    <label className="flex cursor-pointer items-center gap-1.5">
                      <input type="checkbox" checked={notifyCsirt} onChange={(e) => setNotifyCsirt(e.target.checked)} />
                      <span>Notificar CSIRT (NIS2)</span>
                    </label>
                    <label className="flex cursor-pointer items-center gap-1.5">
                      <input type="checkbox" checked={notifySubjects} onChange={(e) => setNotifySubjects(e.target.checked)} />
                      <span>Comunicar afectados</span>
                    </label>
                    <label className="flex cursor-pointer items-center gap-1.5">
                      <input type="checkbox" checked={phasedArt334} onChange={(e) => setPhasedArt334(e.target.checked)} />
                      <span>Entrega por fases (Art. 33.4)</span>
                    </label>
                  </div>
                  <textarea
                    required
                    minLength={15}
                    rows={2}
                    value={rationale}
                    onChange={(e) => setRationale(e.target.value)}
                    placeholder="Justificación motivada (mín. 15 caracteres)..."
                    className="w-full rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-xs text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none"
                  />
                  <button
                    type="submit"
                    disabled={savingDecision}
                    className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
                  >
                    {savingDecision ? "Guardando..." : "Registrar decisión SOC / DPO"}
                  </button>
                </form>
              </section>

              <EvidenceVaultSection entityType="incidents" entityId={detail.ticket.incident_id} />
            </>
          ) : null}
        </div>
      </aside>
    </div>
  );
}
