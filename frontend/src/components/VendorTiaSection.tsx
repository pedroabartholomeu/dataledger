import { useEffect, useState, type FormEvent } from "react";
import { ShieldCheck, Warning } from "@phosphor-icons/react";

import { runVendorTia, saveVendorTiaDecision } from "../api/vendorsClient";
import type {
  GovernmentAccessRisk,
  TIAAssessmentInput,
  TIAAssessmentResult,
  TIADecision,
  TransferMechanism,
  VendorProcessor,
} from "../types/vendors";
import { getTiaBadgeMeta } from "../utils/vendorMetrics";
import { StatusBadge } from "./StatusBadge";

interface VendorTiaSectionProps {
  vendor: VendorProcessor;
  assessments: TIAAssessmentResult[];
  onUpdated: () => Promise<void>;
}

const DEFAULT_TIA_INPUT: TIAAssessmentInput = {
  transfer_mechanism: "none",
  eu_us_dpf_certified: false,
  government_access_risk: "medium",
  supplementary_technical_measures: {
    e2e_encryption_eu_keys: false,
    pseudonymization_pre_transfer: false,
    split_processing: false,
  },
  supplementary_contractual_measures: {
    transparency_report_commitment: false,
    challenge_unlawful_requests: false,
    notify_subject_if_permitted: false,
  },
  notes: "",
};

const MECHANISM_OPTIONS: { value: TransferMechanism; label: string }[] = [
  { value: "none", label: "Ninguno / sin salvaguarda" },
  { value: "adequacy_art_45", label: "Decisión de adecuación (Art. 45 RGPD)" },
  { value: "eu_us_dpf", label: "EU-US Data Privacy Framework" },
  { value: "scc_art_46", label: "Cláusulas Contractuales Tipo / SCC (Art. 46)" },
  { value: "bcr_art_47", label: "Normas Corporativas Vinculantes / BCR (Art. 47)" },
  { value: "derogation_art_49", label: "Excepción puntual (Art. 49 RGPD)" },
];

const RISK_OPTIONS: { value: GovernmentAccessRisk; label: string }[] = [
  { value: "low", label: "Bajo" },
  { value: "medium", label: "Medio" },
  { value: "high", label: "Alto" },
];

const DECISION_LABELS: Record<TIADecision, string> = {
  pending: "Pendiente DPO",
  approved: "Aprobada con seguimiento",
  suspended: "Suspendida por el DPO",
};

const TECH_FIELDS: {
  key: keyof TIAAssessmentInput["supplementary_technical_measures"];
  label: string;
}[] = [
  { key: "e2e_encryption_eu_keys", label: "Cifrado E2E con claves en la UE (fuerte)" },
  { key: "pseudonymization_pre_transfer", label: "Seudonimización previa a la transferencia (fuerte)" },
  { key: "split_processing", label: "Procesamiento dividido entre encargados" },
];

const CONTRACT_FIELDS: {
  key: keyof TIAAssessmentInput["supplementary_contractual_measures"];
  label: string;
}[] = [
  { key: "transparency_report_commitment", label: "Compromiso de informe de transparencia" },
  { key: "challenge_unlawful_requests", label: "Impugnación de requerimientos ilícitos" },
  { key: "notify_subject_if_permitted", label: "Notificación al interesado si es legalmente posible" },
];

export function VendorTiaSection({ vendor, assessments, onUpdated }: VendorTiaSectionProps) {
  const latest = assessments[0] ?? null;

  const [input, setInput] = useState<TIAAssessmentInput>(DEFAULT_TIA_INPUT);
  const [running, setRunning] = useState(false);
  const [runError, setRunError] = useState<string | null>(null);

  const [decidedBy, setDecidedBy] = useState("DPO Interno");
  const [decision, setDecision] = useState<TIADecision>("suspended");
  const [rationale, setRationale] = useState("");
  const [savingDecision, setSavingDecision] = useState(false);
  const [decisionError, setDecisionError] = useState<string | null>(null);

  useEffect(() => {
    setInput(
      latest
        ? {
            ...latest.input_snapshot,
            supplementary_technical_measures: {
              ...latest.input_snapshot.supplementary_technical_measures,
            },
            supplementary_contractual_measures: {
              ...latest.input_snapshot.supplementary_contractual_measures,
            },
          }
        : {
            ...DEFAULT_TIA_INPUT,
            supplementary_technical_measures: { ...DEFAULT_TIA_INPUT.supplementary_technical_measures },
            supplementary_contractual_measures: {
              ...DEFAULT_TIA_INPUT.supplementary_contractual_measures,
            },
          },
    );
    setDecision(
      latest?.dpo_decision && latest.dpo_decision !== "pending"
        ? latest.dpo_decision
        : latest?.outcome === "transfer_blocked_unmitigated"
          ? "suspended"
          : "approved",
    );
    setRationale(latest?.dpo_rationale ?? "");
    setRunError(null);
    setDecisionError(null);
  }, [vendor.id, latest?.tia_id]);

  const handleEvaluate = async (e: FormEvent) => {
    e.preventDefault();
    setRunning(true);
    setRunError(null);
    try {
      await runVendorTia(vendor.id, input);
      await onUpdated();
    } catch (err) {
      setRunError(err instanceof Error ? err.message : "No se pudo evaluar el TIA.");
    } finally {
      setRunning(false);
    }
  };

  const handleDecision = async (e: FormEvent) => {
    e.preventDefault();
    if (!latest) {
      return;
    }
    if ((decision === "approved" || decision === "suspended") && rationale.trim().length < 15) {
      setDecisionError("La motivación del DPO requiere al menos 15 caracteres.");
      return;
    }
    setSavingDecision(true);
    setDecisionError(null);
    try {
      await saveVendorTiaDecision(vendor.id, latest.tia_id, {
        dpo_decision: decision,
        dpo_rationale: rationale.trim(),
        decided_by: decidedBy.trim() || "DPO Interno",
      });
      await onUpdated();
    } catch (err) {
      setDecisionError(err instanceof Error ? err.message : "No se pudo guardar la decisión DPO.");
    } finally {
      setSavingDecision(false);
    }
  };

  const badge = getTiaBadgeMeta(vendor, latest);

  return (
    <div className="space-y-4">
      <section className="rounded border border-[var(--border)] bg-[var(--bg)] p-3 space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="text-xs font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
            Resultado determinista (Schrems II / CEPD 01/2020)
          </span>
          {badge && <StatusBadge tone={badge.tone}>{badge.label}</StatusBadge>}
        </div>
        {latest ? (
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2 font-mono text-[11px] text-[var(--text-secondary)] tabular-nums">
              <span>{latest.tia_id}</span>
              <span>· Regla: {latest.triggered_rules.join(", ")}</span>
              <span>· v{latest.rules_version}</span>
              <span>· {DECISION_LABELS[latest.dpo_decision]}</span>
            </div>
            <p className="text-[var(--text-primary)]">{latest.explanation}</p>
            <div className="flex flex-wrap gap-3 text-[11px] text-[var(--text-secondary)]">
              <span>
                Fuera EEE:{" "}
                <strong className="font-mono text-[var(--text-primary)]">
                  {latest.non_eea_countries.join(", ") || "Ninguno"}
                </strong>
              </span>
              {latest.inherited_sensitive_rat_ids.length > 0 && (
                <span>
                  RAT sensibles (Art. 9/menores):{" "}
                  <strong className="font-mono text-[var(--warning)]">
                    {latest.inherited_sensitive_rat_ids.join(", ")}
                  </strong>
                </span>
              )}
            </div>
            <p className="inline-flex items-center gap-1 text-[11px] text-[var(--text-secondary)]">
              <Warning size={13} aria-hidden="true" />
              Supervisión humana obligatoria antes de autorizar o suspender la transferencia.
            </p>
          </div>
        ) : (
          <p className="text-[var(--text-secondary)]">
            Este encargado todavía no tiene evaluaciones TIA registradas.
          </p>
        )}
      </section>

      <form
        onSubmit={(e) => void handleEvaluate(e)}
        className="space-y-3 rounded border border-[var(--border)] bg-[var(--bg)] p-3"
      >
        <h3 className="text-xs font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
          Nueva evaluación TIA
        </h3>
        <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
          <label className="space-y-1">
            <span className="text-[11px] text-[var(--text-secondary)]">Mecanismo Capítulo V</span>
            <select
              value={input.transfer_mechanism}
              onChange={(e) =>
                setInput((prev) => ({
                  ...prev,
                  transfer_mechanism: e.target.value as TransferMechanism,
                }))
              }
              className="w-full rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-[var(--text-primary)]"
            >
              {MECHANISM_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </label>
          <label className="space-y-1">
            <span className="text-[11px] text-[var(--text-secondary)]">
              Riesgo acceso gubernamental
            </span>
            <select
              value={input.government_access_risk}
              onChange={(e) =>
                setInput((prev) => ({
                  ...prev,
                  government_access_risk: e.target.value as GovernmentAccessRisk,
                }))
              }
              className="w-full rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-[var(--text-primary)]"
            >
              {RISK_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </label>
        </div>

        <label className="flex cursor-pointer items-center gap-2 text-[var(--text-primary)]">
          <input
            type="checkbox"
            checked={input.eu_us_dpf_certified}
            onChange={(e) =>
              setInput((prev) => ({ ...prev, eu_us_dpf_certified: e.target.checked }))
            }
          />
          Certificación EU-US Data Privacy Framework vigente (para transferencias a US)
        </label>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div className="space-y-1.5">
            <span className="text-[11px] font-medium text-[var(--text-secondary)]">
              Medidas técnicas suplementarias
            </span>
            {TECH_FIELDS.map(({ key, label }) => (
              <label key={key} className="flex cursor-pointer items-start gap-2 text-[var(--text-primary)]">
                <input
                  type="checkbox"
                  className="mt-0.5"
                  checked={input.supplementary_technical_measures[key]}
                  onChange={(e) =>
                    setInput((prev) => ({
                      ...prev,
                      supplementary_technical_measures: {
                        ...prev.supplementary_technical_measures,
                        [key]: e.target.checked,
                      },
                    }))
                  }
                />
                <span>{label}</span>
              </label>
            ))}
          </div>
          <div className="space-y-1.5">
            <span className="text-[11px] font-medium text-[var(--text-secondary)]">
              Medidas contractuales suplementarias
            </span>
            {CONTRACT_FIELDS.map(({ key, label }) => (
              <label key={key} className="flex cursor-pointer items-start gap-2 text-[var(--text-primary)]">
                <input
                  type="checkbox"
                  className="mt-0.5"
                  checked={input.supplementary_contractual_measures[key]}
                  onChange={(e) =>
                    setInput((prev) => ({
                      ...prev,
                      supplementary_contractual_measures: {
                        ...prev.supplementary_contractual_measures,
                        [key]: e.target.checked,
                      },
                    }))
                  }
                />
                <span>{label}</span>
              </label>
            ))}
          </div>
        </div>

        <textarea
          rows={2}
          value={input.notes}
          onChange={(e) => setInput((prev) => ({ ...prev, notes: e.target.value }))}
          placeholder="Contexto técnico-jurídico de la transferencia (sin PII real)"
          className="w-full rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-[var(--text-primary)]"
        />
        {runError && <p className="text-[var(--critical)]">{runError}</p>}
        <button
          type="submit"
          disabled={running}
          className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 font-medium text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
        >
          <ShieldCheck size={14} aria-hidden="true" />
          {running ? "Evaluando..." : "Ejecutar evaluación TIA"}
        </button>
      </form>

      {latest && (
        <form
          onSubmit={(e) => void handleDecision(e)}
          className="space-y-2.5 rounded border border-[var(--border)] bg-[var(--bg)] p-3"
        >
          <h3 className="text-xs font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
            Decisión motivada del DPO sobre {latest.tia_id}
          </h3>
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            <select
              aria-label="Decisión DPO sobre TIA"
              value={decision}
              onChange={(e) => setDecision(e.target.value as TIADecision)}
              className="rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-[var(--text-primary)]"
            >
              <option value="pending">Pendiente</option>
              <option value="approved">Aprobada con seguimiento</option>
              <option value="suspended">Suspendida por el DPO</option>
            </select>
            <input
              value={decidedBy}
              onChange={(e) => setDecidedBy(e.target.value)}
              placeholder="Responsable DPO"
              className="rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-[var(--text-primary)]"
            />
          </div>
          <textarea
            rows={2}
            value={rationale}
            onChange={(e) => setRationale(e.target.value)}
            placeholder="Motivación jurídica (mín. 15 caracteres para aprobar o suspender)"
            className="w-full rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-[var(--text-primary)]"
          />
          {decisionError && <p className="text-[var(--critical)]">{decisionError}</p>}
          <button
            type="submit"
            disabled={savingDecision}
            className="cursor-pointer rounded border border-[var(--border)] bg-[var(--surface)] px-3 py-1.5 font-medium text-[var(--text-primary)] hover:bg-[var(--bg)] disabled:opacity-50"
          >
            {savingDecision ? "Guardando..." : "Guardar decisión DPO"}
          </button>
        </form>
      )}

      <section className="space-y-2">
        <h3 className="text-xs font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
          Historial TIA append-only ({assessments.length})
        </h3>
        {assessments.length === 0 ? (
          <p className="text-[var(--text-secondary)]">Sin evaluaciones previas.</p>
        ) : (
          <ul className="space-y-1.5">
            {assessments.map((item) => {
              const rowBadge = getTiaBadgeMeta(vendor, item);
              return (
                <li
                  key={item.tia_id}
                  className="rounded border border-[var(--border)] bg-[var(--bg)] px-3 py-2"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-mono text-[11px] font-medium text-[var(--text-primary)]">
                      {item.tia_id} · {item.triggered_rules.join(", ")}
                    </span>
                    <div className="flex items-center gap-1.5">
                      {rowBadge && <StatusBadge tone={rowBadge.tone}>{rowBadge.label}</StatusBadge>}
                      <span className="font-mono text-[11px] tabular-nums text-[var(--text-secondary)]">
                        {item.evaluated_at_utc.slice(0, 19).replace("T", " ")}
                      </span>
                    </div>
                  </div>
                  <p className="mt-1 text-[11px] text-[var(--text-secondary)]">{item.explanation}</p>
                </li>
              );
            })}
          </ul>
        )}
      </section>
    </div>
  );
}
