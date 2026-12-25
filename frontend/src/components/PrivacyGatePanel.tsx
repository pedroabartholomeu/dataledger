import { useCallback, useEffect, useState } from "react";
import {
  CheckCircle,
  DownloadSimple,
  FilePlus,
  Plus,
  ShieldWarning,
  X,
} from "@phosphor-icons/react";

import {
  createPrivacyGateAssessment,
  downloadPrivacyGatePdf,
  listPrivacyGateAssessments,
  provisionPrivacyGateEntities,
  recordPrivacyGateDecision,
} from "../api/privacyGateClient";
import type {
  GateVerdict,
  LegalBasisCandidate,
  PrivacyGateAssessment,
  PrivacyGateInput,
} from "../types/privacyGate";
import type { AppViewId } from "../utils/navigation";

interface PrivacyGatePanelProps {
  connected: boolean;
  openCreateToken?: number;
  onDataChanged: () => void;
  onNavigate: (view: AppViewId) => void;
}

const DEFAULT_FORM: PrivacyGateInput = {
  project_name: "",
  business_area: "",
  summary: "",
  target_launch_utc: "",
  processes_personal_data: true,
  involves_special_categories_or_minors: false,
  legal_basis_candidate: "contract",
  uses_external_vendor_or_saas: false,
  vendor_name_candidate: "",
  vendor_country_code: "ES",
  involves_profiling_or_large_scale_monitoring: false,
  uses_ai_or_automated_decisions: false,
  long_term_data_retention: false,
  handles_critical_operational_service: false,
};

const VERDICT_META: Record<GateVerdict, { label: string; cls: string }> = {
  fast_track_low_risk: {
    label: "Vía rápida",
    cls: "border-[var(--ok)] text-[var(--ok)]",
  },
  conditional_approval_controls_required: {
    label: "Condicional",
    cls: "border-[var(--warn)] text-[var(--warn)]",
  },
  hold_mandatory_assessments_before_launch: {
    label: "Hold Art. 25",
    cls: "border-[var(--critical)] text-[var(--critical)]",
  },
};

const DECISION_LABELS = {
  pending: "Pendiente DPO",
  approved_to_launch: "Aprobado",
  blocked_pending_remediation: "Bloqueado",
};

const LEGAL_BASIS_OPTIONS: { value: LegalBasisCandidate; label: string }[] = [
  { value: "contract", label: "Contrato (Art. 6.1.b)" },
  { value: "legal_obligation", label: "Obligación legal (Art. 6.1.c)" },
  { value: "consent", label: "Consentimiento (Art. 6.1.a)" },
  { value: "legitimate_interest", label: "Interés legítimo (Art. 6.1.f)" },
  { value: "public_interest", label: "Interés público (Art. 6.1.e)" },
];

export function PrivacyGatePanel({
  connected,
  openCreateToken = 0,
  onDataChanged,
  onNavigate,
}: PrivacyGatePanelProps) {
  const [items, setItems] = useState<PrivacyGateAssessment[]>([]);
  const [pendingCount, setPendingCount] = useState(0);
  const [holdCount, setHoldCount] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState<PrivacyGateInput>(DEFAULT_FORM);
  const [submitting, setSubmitting] = useState(false);
  const [provisioningId, setProvisioningId] = useState<string | null>(null);
  const [decisionTarget, setDecisionTarget] = useState<PrivacyGateAssessment | null>(null);
  const [decisionValue, setDecisionValue] = useState<"approved_to_launch" | "blocked_pending_remediation">(
    "blocked_pending_remediation"
  );
  const [decisionRationale, setDecisionRationale] = useState("");

  const load = useCallback(async () => {
    if (!connected) return;
    setLoading(true);
    setError(null);
    try {
      const data = await listPrivacyGateAssessments();
      setItems(data.items);
      setPendingCount(data.pending_count);
      setHoldCount(data.hold_count);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo cargar Privacy Gate.");
    } finally {
      setLoading(false);
    }
  }, [connected]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    if (openCreateToken > 0) {
      setForm(DEFAULT_FORM);
      setModalOpen(true);
    }
  }, [openCreateToken]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const created = await createPrivacyGateAssessment({
        ...form,
        target_launch_utc: form.target_launch_utc || null,
      });
      setModalOpen(false);
      setForm(DEFAULT_FORM);
      setNotice(`Evaluación ${created.gate_id} registrada y sellada en SHA-256.`);
      await load();
      onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo crear la evaluación.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleProvision = async (gateId: string) => {
    setProvisioningId(gateId);
    setError(null);
    try {
      const result = await provisionPrivacyGateEntities(gateId);
      setNotice(
        result.already_provisioned
          ? `${gateId} ya tenía borradores provisionados (sin duplicados).`
          : `${gateId} provisionado: RAT ${result.rat_activity_id ?? "-"}, VND ${result.vendor_id ?? "-"}, ${result.capa_ids.length} CAPA.`
      );
      await load();
      onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo provisionar el proyecto.");
    } finally {
      setProvisioningId(null);
    }
  };

  const handleSaveDecision = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!decisionTarget) return;
    setError(null);
    try {
      await recordPrivacyGateDecision(
        decisionTarget.gate_id,
        decisionValue,
        decisionRationale.trim()
      );
      setNotice(`Decisión DPO guardada en ${decisionTarget.gate_id}.`);
      setDecisionTarget(null);
      setDecisionRationale("");
      await load();
      onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo guardar la decisión.");
    }
  };

  const provisionedCount = items.filter((i) => i.provisioned_entities !== null).length;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="font-heading text-base font-bold text-[var(--text-primary)]">
            Privacy Gate — Privacidad desde el Diseño (Art. 25 RGPD)
          </h2>
          <p className="text-xs text-[var(--text-secondary)]">
            Triaje preventivo de 10 señales deterministas antes del lanzamiento de iniciativas.
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            setForm(DEFAULT_FORM);
            setModalOpen(true);
          }}
          className="inline-flex cursor-pointer items-center gap-1.5 rounded bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)]"
        >
          <Plus size={14} aria-hidden="true" />
          Nueva evaluación
        </button>
      </div>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {[
          { label: "Total evaluaciones", value: items.length },
          { label: "Pendientes DPO", value: pendingCount },
          { label: "En espera (Hold)", value: holdCount },
          { label: "Provisionadas", value: provisionedCount },
        ].map((kpi) => (
          <div key={kpi.label} className="rounded border border-[var(--border)] bg-[var(--surface)] p-3">
            <p className="text-[11px] text-[var(--text-secondary)]">{kpi.label}</p>
            <p className="mt-1 font-heading text-xl font-bold tabular-nums text-[var(--text-primary)]">
              {kpi.value}
            </p>
          </div>
        ))}
      </div>

      {error && (
        <div className="rounded border border-[var(--critical)] bg-[var(--surface)] px-3 py-2 text-xs text-[var(--critical)]">
          {error}
        </div>
      )}
      {notice && (
        <div className="flex items-center justify-between rounded border border-[var(--ok)] bg-[var(--surface)] px-3 py-2 text-xs text-[var(--ok)]">
          <span>{notice}</span>
          <button type="button" onClick={() => setNotice(null)} className="cursor-pointer">
            <X size={14} />
          </button>
        </div>
      )}

      {loading && items.length === 0 ? (
        <div className="rounded border border-[var(--border)] bg-[var(--surface)] p-6 text-center text-xs text-[var(--text-secondary)]">
          Cargando evaluaciones Privacy Gate...
        </div>
      ) : items.length === 0 ? (
        <div className="rounded border border-[var(--border)] bg-[var(--surface)] p-6 text-center text-xs text-[var(--text-secondary)]">
          No hay evaluaciones registradas en este workspace. Crea la primera para evaluar un nuevo proyecto.
        </div>
      ) : (
        <div className="space-y-3">
          {items.map((item) => {
            const vMeta = VERDICT_META[item.gate_verdict];
            const d = item.input_snapshot;
            const pe = item.provisioned_entities;
            return (
              <article
                key={item.gate_id}
                className="rounded border border-[var(--border)] bg-[var(--surface)] p-4"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0 space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-semibold tabular-nums text-[var(--text-secondary)]">
                        {item.gate_id}
                      </span>
                      <h3 className="font-heading text-sm font-bold text-[var(--text-primary)]">
                        {d.project_name}
                      </h3>
                      <span className={`rounded border px-2 py-0.5 text-[11px] font-medium ${vMeta.cls}`}>
                        {vMeta.label}
                      </span>
                      <span className="rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-0.5 text-[11px] text-[var(--text-secondary)]">
                        {DECISION_LABELS[item.dpo_decision]}
                      </span>
                    </div>
                    <p className="text-xs text-[var(--text-secondary)]">
                      {d.business_area}
                      {d.uses_external_vendor_or_saas
                        ? ` · Proveedor: ${d.vendor_name_candidate || "Por definir"} (${d.vendor_country_code})`
                        : ""}
                      {d.target_launch_utc ? ` · Lanzamiento: ${d.target_launch_utc}` : ""}
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    {item.required_obligations.length > 0 && (
                      <button
                        type="button"
                        disabled={provisioningId === item.gate_id}
                        onClick={() => void handleProvision(item.gate_id)}
                        className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--surface)] disabled:opacity-50"
                      >
                        {pe ? <CheckCircle size={13} className="text-[var(--ok)]" /> : <FilePlus size={13} />}
                        {provisioningId === item.gate_id
                          ? "Provisionando..."
                          : pe
                            ? "Provisionado"
                            : "Provisionar borradores"}
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => {
                        setDecisionTarget(item);
                        setDecisionValue(
                          item.dpo_decision === "approved_to_launch"
                            ? "approved_to_launch"
                            : "blocked_pending_remediation"
                        );
                        setDecisionRationale(item.dpo_rationale);
                      }}
                      className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1 text-xs font-medium text-[var(--text-primary)]"
                    >
                      <ShieldWarning size={13} />
                      Decisión DPO
                    </button>
                    <button
                      type="button"
                      onClick={() => void downloadPrivacyGatePdf(item.gate_id)}
                      className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1 text-xs font-medium text-[var(--text-primary)]"
                    >
                      <DownloadSimple size={13} />
                      PDF
                    </button>
                  </div>
                </div>

                {pe && (
                  <div className="mt-2 flex flex-wrap gap-1.5 text-[11px]">
                    {pe.rat_activity_id && (
                      <button
                        type="button"
                        onClick={() => onNavigate("rat")}
                        className="cursor-pointer rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-0.5 font-mono text-[var(--text-primary)]"
                      >
                        RAT: {pe.rat_activity_id}
                      </button>
                    )}
                    {pe.vendor_id && (
                      <button
                        type="button"
                        onClick={() => onNavigate("vendors")}
                        className="cursor-pointer rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-0.5 font-mono text-[var(--text-primary)]"
                      >
                        VND: {pe.vendor_id}
                      </button>
                    )}
                    {pe.capa_ids.length > 0 && (
                      <button
                        type="button"
                        onClick={() => onNavigate("capa")}
                        className="cursor-pointer rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-0.5 font-mono text-[var(--text-primary)]"
                      >
                        CAPA: {pe.capa_ids.join(", ")}
                      </button>
                    )}
                  </div>
                )}

                {item.required_obligations.length > 0 && (
                  <div className="mt-3 grid grid-cols-1 gap-2 md:grid-cols-2">
                    {item.required_obligations.map((ob) => (
                      <div
                        key={ob.code}
                        className="flex items-start justify-between gap-2 rounded border border-[var(--border)] bg-[var(--bg)] p-2.5 text-xs"
                      >
                        <div className="min-w-0">
                          <div className="flex items-center gap-1.5">
                            <span
                              className={`text-[10px] font-semibold uppercase ${
                                ob.blocking ? "text-[var(--critical)]" : "text-[var(--text-secondary)]"
                              }`}
                            >
                              {ob.blocking ? "Bloqueante" : "Condicional"}
                            </span>
                            <span className="truncate font-medium text-[var(--text-primary)]">
                              {ob.title}
                            </span>
                          </div>
                          <p className="mt-0.5 text-[11px] text-[var(--text-secondary)]">{ob.legal_ref}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </article>
            );
          })}
        </div>
      )}

      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <form
            onSubmit={handleSubmit}
            className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded border border-[var(--border)] bg-[var(--surface)] p-5 shadow-lg"
          >
            <div className="flex items-center justify-between border-b border-[var(--border)] pb-3">
              <h3 className="font-heading text-sm font-bold text-[var(--text-primary)]">
                Nueva evaluación Privacy Gate (Art. 25 RGPD)
              </h3>
              <button type="button" onClick={() => setModalOpen(false)} className="cursor-pointer">
                <X size={16} />
              </button>
            </div>
            <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
              <label className="text-xs">
                <span className="text-[var(--text-secondary)]">Proyecto / iniciativa *</span>
                <input
                  required
                  minLength={3}
                  value={form.project_name}
                  onChange={(e) => setForm({ ...form, project_name: e.target.value })}
                  className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs text-[var(--text-primary)]"
                />
              </label>
              <label className="text-xs">
                <span className="text-[var(--text-secondary)]">Área de negocio *</span>
                <input
                  required
                  minLength={2}
                  value={form.business_area}
                  onChange={(e) => setForm({ ...form, business_area: e.target.value })}
                  className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs text-[var(--text-primary)]"
                />
              </label>
              <label className="text-xs sm:col-span-2">
                <span className="text-[var(--text-secondary)]">Descripción breve (sin PII)</span>
                <textarea
                  rows={2}
                  value={form.summary}
                  onChange={(e) => setForm({ ...form, summary: e.target.value })}
                  className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs text-[var(--text-primary)]"
                />
              </label>
              <label className="text-xs">
                <span className="text-[var(--text-secondary)]">Base legitimadora candidata</span>
                <select
                  value={form.legal_basis_candidate}
                  onChange={(e) =>
                    setForm({ ...form, legal_basis_candidate: e.target.value as LegalBasisCandidate })
                  }
                  className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs text-[var(--text-primary)]"
                >
                  {LEGAL_BASIS_OPTIONS.map((o) => (
                    <option key={o.value} value={o.value}>
                      {o.label}
                    </option>
                  ))}
                </select>
              </label>
              <label className="text-xs">
                <span className="text-[var(--text-secondary)]">Fecha objetivo de lanzamiento</span>
                <input
                  type="date"
                  value={form.target_launch_utc ?? ""}
                  onChange={(e) => setForm({ ...form, target_launch_utc: e.target.value })}
                  className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs text-[var(--text-primary)]"
                />
              </label>
            </div>

            <div className="mt-4 grid grid-cols-1 gap-2 rounded border border-[var(--border)] bg-[var(--bg)] p-3 text-xs sm:grid-cols-2">
              {(
                [
                  ["processes_personal_data", "Trata datos personales"],
                  ["involves_special_categories_or_minors", "Categorías especiales (Art. 9) o menores"],
                  ["uses_external_vendor_or_saas", "Usa proveedor externo o SaaS"],
                  ["involves_profiling_or_large_scale_monitoring", "Perfilado o monitorización a gran escala"],
                  ["uses_ai_or_automated_decisions", "Usa IA o decisiones automatizadas"],
                  ["long_term_data_retention", "Retención prolongada de datos"],
                  ["handles_critical_operational_service", "Servicio operativo crítico (NIS2/ENS)"],
                ] as const
              ).map(([field, label]) => (
                <label key={field} className="flex cursor-pointer items-center gap-2">
                  <input
                    type="checkbox"
                    checked={form[field]}
                    onChange={(e) => setForm({ ...form, [field]: e.target.checked })}
                  />
                  <span className="text-[var(--text-primary)]">{label}</span>
                </label>
              ))}
            </div>

            {form.uses_external_vendor_or_saas && (
              <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-2">
                <label className="text-xs">
                  <span className="text-[var(--text-secondary)]">Nombre del proveedor candidato</span>
                  <input
                    value={form.vendor_name_candidate}
                    onChange={(e) => setForm({ ...form, vendor_name_candidate: e.target.value })}
                    className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs text-[var(--text-primary)]"
                  />
                </label>
                <label className="text-xs">
                  <span className="text-[var(--text-secondary)]">País ISO-2 del proveedor</span>
                  <input
                    maxLength={2}
                    value={form.vendor_country_code}
                    onChange={(e) =>
                      setForm({ ...form, vendor_country_code: e.target.value.toUpperCase() })
                    }
                    className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 font-mono text-xs text-[var(--text-primary)]"
                  />
                </label>
              </div>
            )}

            <div className="mt-4 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setModalOpen(false)}
                className="cursor-pointer rounded border border-[var(--border)] px-3 py-1.5 text-xs text-[var(--text-primary)]"
              >
                Cancelar
              </button>
              <button
                type="submit"
                disabled={submitting}
                className="cursor-pointer rounded bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)] disabled:opacity-50"
              >
                {submitting ? "Evaluando..." : "Evaluar iniciativa"}
              </button>
            </div>
          </form>
        </div>
      )}

      {decisionTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <form
            onSubmit={handleSaveDecision}
            className="w-full max-w-md rounded border border-[var(--border)] bg-[var(--surface)] p-5 shadow-lg"
          >
            <h3 className="font-heading text-sm font-bold text-[var(--text-primary)]">
              Decisión DPO — {decisionTarget.gate_id}
            </h3>
            <label className="mt-3 block text-xs">
              <span className="text-[var(--text-secondary)]">Resolución</span>
              <select
                value={decisionValue}
                onChange={(e) =>
                  setDecisionValue(
                    e.target.value as "approved_to_launch" | "blocked_pending_remediation"
                  )
                }
                className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs text-[var(--text-primary)]"
              >
                <option value="blocked_pending_remediation">Bloqueado hasta remediación</option>
                <option value="approved_to_launch">Aprobado para lanzamiento</option>
              </select>
            </label>
            <label className="mt-3 block text-xs">
              <span className="text-[var(--text-secondary)]">Motivación (mín. 5 caracteres)</span>
              <textarea
                required
                minLength={5}
                rows={3}
                value={decisionRationale}
                onChange={(e) => setDecisionRationale(e.target.value)}
                className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs text-[var(--text-primary)]"
              />
            </label>
            <div className="mt-4 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setDecisionTarget(null)}
                className="cursor-pointer rounded border border-[var(--border)] px-3 py-1.5 text-xs"
              >
                Cancelar
              </button>
              <button
                type="submit"
                className="cursor-pointer rounded bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)]"
              >
                Guardar decisión
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
