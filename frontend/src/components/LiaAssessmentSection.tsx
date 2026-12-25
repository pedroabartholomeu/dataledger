import { useCallback, useEffect, useState, type FormEvent } from "react";
import { DownloadSimple } from "@phosphor-icons/react";

import { createLia, decideLia, downloadLiaPdf, listLia } from "../api/riskClient";
import type { LIAAssessmentInput, LIAAssessmentResult, LIADecision } from "../types/risk";
import type { CapaFormPrefill } from "./CapaFormModal";
import { StatusBadge } from "./StatusBadge";

interface LiaAssessmentSectionProps {
  activityId: string;
  activityName: string;
  usesLegitimateInterest: boolean;
  onUpdated: () => Promise<void>;
  onCreateCapa?: (prefill: CapaFormPrefill) => void;
}

const OUTCOME_META = {
  lia_passed: { label: "Superada", tone: "ok" },
  lia_passed_with_safeguards: { label: "Superada con salvaguardas", tone: "warning" },
  lia_failed_rely_on_other_basis: { label: "No superada (cambiar base)", tone: "critical" },
} as const;

const DEFAULT_INPUT: LIAAssessmentInput = {
  legitimate_interest_specific_and_real: true,
  interest_description: "",
  strictly_necessary: true,
  less_intrusive_alternative_exists: false,
  reasonable_expectation_by_subject: true,
  involves_vulnerable_or_minors: false,
  involves_special_categories: false,
  clear_opt_out_mechanism: true,
  additional_safeguards_applied: false,
  safeguards_notes: "",
};

export function LiaAssessmentSection({
  activityId,
  activityName,
  usesLegitimateInterest,
  onUpdated,
  onCreateCapa,
}: LiaAssessmentSectionProps) {
  const [items, setItems] = useState<LIAAssessmentResult[]>([]);
  const [form, setForm] = useState<LIAAssessmentInput>(DEFAULT_INPUT);
  const [saving, setSaving] = useState(false);
  const [deciding, setDeciding] = useState(false);
  const [decision, setDecision] = useState<LIADecision>("approved");
  const [rationale, setRationale] = useState("");
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setItems(await listLia(activityId));
    } catch {
      setItems([]);
    }
  }, [activityId]);

  useEffect(() => {
    void load();
  }, [load]);

  const latest = items[0] ?? null;

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await createLia(activityId, form);
      await load();
      await onUpdated();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo guardar el test LIA.");
    } finally {
      setSaving(false);
    }
  };

  const handleDecision = async () => {
    if (!latest) return;
    setDeciding(true);
    try {
      await decideLia(activityId, latest.lia_id, {
        dpo_decision: decision,
        dpo_rationale: rationale,
        decided_by: "DPO",
      });
      setRationale("");
      await load();
      await onUpdated();
    } finally {
      setDeciding(false);
    }
  };

  return (
    <div className="space-y-4 text-xs">
      {usesLegitimateInterest && !latest && (
        <div className="rounded border border-[var(--warning)]/40 bg-[var(--warning)]/10 p-2.5 text-[var(--warning)]">
          Este tratamiento declara <strong>interés legítimo (Art. 6.1.f)</strong> y aún no tiene Test LIA documentado.
        </div>
      )}

      {latest && (
        <div className="space-y-2.5 rounded border border-[var(--border)] bg-[var(--bg)] p-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono font-semibold text-[var(--text-primary)]">{latest.lia_id}</span>
              <StatusBadge tone={OUTCOME_META[latest.outcome].tone}>
                {OUTCOME_META[latest.outcome].label}
              </StatusBadge>
            </div>
            <div className="flex items-center gap-1.5">
              {onCreateCapa && latest.outcome === "lia_failed_rely_on_other_basis" && (
                <button
                  type="button"
                  onClick={() =>
                    onCreateCapa({
                      source_module: "lia",
                      source_entity_id: activityId,
                      title: `Revisar base legitimadora Art. 6.1.f en ${activityName}`,
                      severity: "high",
                      owner_role: "DPO",
                    })
                  }
                  className="cursor-pointer rounded border border-[var(--critical)] px-2 py-1 text-[11px] font-medium text-[var(--critical)]"
                >
                  Crear CAPA
                </button>
              )}
              <button
                type="button"
                onClick={() => void downloadLiaPdf(activityId, latest.lia_id)}
                className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--surface)] px-2 py-1 text-[11px] font-medium text-[var(--text-primary)]"
              >
                <DownloadSimple size={12} aria-hidden="true" />
                PDF
              </button>
            </div>
          </div>
          <p className="text-[11px] text-[var(--text-secondary)]">{latest.explanation}</p>
          <p className="text-[11px] text-[var(--text-secondary)]">
            Reglas: {latest.triggered_rules.join(", ")} · Decisión DPO:{" "}
            <strong className="text-[var(--text-primary)]">{latest.dpo_decision}</strong>
          </p>
          <div className="flex flex-wrap items-center gap-2 border-t border-[var(--border)] pt-2">
            <select
              value={decision}
              onChange={(e) => setDecision(e.target.value as LIADecision)}
              className="rounded border border-[var(--border)] bg-[var(--surface)] px-2 py-1 text-[11px] text-[var(--text-primary)]"
            >
              <option value="approved">Aprobado</option>
              <option value="rejected_change_basis">Rechazado (cambiar base)</option>
            </select>
            <input
              type="text"
              value={rationale}
              onChange={(e) => setRationale(e.target.value)}
              placeholder="Motivación DPO..."
              className="min-w-0 flex-1 rounded border border-[var(--border)] bg-[var(--surface)] px-2 py-1 text-[11px] text-[var(--text-primary)]"
            />
            <button
              type="button"
              disabled={deciding}
              onClick={() => void handleDecision()}
              className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-2.5 py-1 text-[11px] font-medium text-[var(--surface)]"
            >
              {deciding ? "..." : "Registrar"}
            </button>
          </div>
        </div>
      )}

      <form onSubmit={(e) => void handleSubmit(e)} className="space-y-3 rounded border border-[var(--border)] p-3">
        <h3 className="font-heading text-xs font-bold text-[var(--text-primary)]">
          Nuevo Test de Ponderación LIA (Art. 6.1.f)
        </h3>
        <div className="space-y-1.5">
          <p className="text-[11px] font-semibold text-[var(--text-primary)]">1. Idoneidad</p>
          <label className="flex items-center gap-1.5 text-[11px]">
            <input
              type="checkbox"
              checked={form.legitimate_interest_specific_and_real}
              onChange={(e) =>
                setForm((p) => ({ ...p, legitimate_interest_specific_and_real: e.target.checked }))
              }
            />
            Interés legítimo específico, real y lícito
          </label>
          <input
            type="text"
            value={form.interest_description}
            onChange={(e) => setForm((p) => ({ ...p, interest_description: e.target.value }))}
            placeholder="Descripción breve del interés perseguido..."
            className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-[11px]"
          />
        </div>
        <div className="space-y-1.5">
          <p className="text-[11px] font-semibold text-[var(--text-primary)]">2. Necesidad</p>
          <label className="flex items-center gap-1.5 text-[11px]">
            <input
              type="checkbox"
              checked={form.strictly_necessary}
              onChange={(e) => setForm((p) => ({ ...p, strictly_necessary: e.target.checked }))}
            />
            Tratamiento estrictamente necesario
          </label>
          <label className="flex items-center gap-1.5 text-[11px]">
            <input
              type="checkbox"
              checked={form.less_intrusive_alternative_exists}
              onChange={(e) =>
                setForm((p) => ({ ...p, less_intrusive_alternative_exists: e.target.checked }))
              }
            />
            Existe una alternativa menos intrusiva
          </label>
        </div>
        <div className="space-y-1.5">
          <p className="text-[11px] font-semibold text-[var(--text-primary)]">3. Ponderación</p>
          <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
            {(
              [
                ["reasonable_expectation_by_subject", "Expectativa razonable del titular"],
                ["involves_vulnerable_or_minors", "Afecta a menores o vulnerables"],
                ["involves_special_categories", "Incluye categorías especiales Art. 9"],
                ["clear_opt_out_mechanism", "Mecanismo claro de opt-out"],
                ["additional_safeguards_applied", "Salvaguardas adicionales aplicadas"],
              ] as const
            ).map(([key, label]) => (
              <label key={key} className="flex items-center gap-1.5 text-[11px]">
                <input
                  type="checkbox"
                  checked={form[key]}
                  onChange={(e) => setForm((p) => ({ ...p, [key]: e.target.checked }))}
                />
                {label}
              </label>
            ))}
          </div>
        </div>
        {error && <p className="text-[11px] text-[var(--critical)]">{error}</p>}
        <button
          type="submit"
          disabled={saving}
          className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)]"
        >
          {saving ? "Evaluando..." : "Evaluar y guardar LIA"}
        </button>
      </form>
    </div>
  );
}
