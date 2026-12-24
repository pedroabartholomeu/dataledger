import { useEffect, useState, type FormEvent } from "react";
import { ShieldCheck, Warning } from "@phosphor-icons/react";

import { ApiError, runDpiaScreening, saveDpiaDecision } from "../api/ratClient";
import type {
  DPIADecision,
  DPIAScreeningInput,
  DPIAScreeningResult,
  TreatmentActivity,
} from "../types/rat";
import { getDpiaBadgeMeta } from "../utils/metrics";
import { StatusBadge } from "./StatusBadge";

interface DpiaScreeningSectionProps {
  activity: TreatmentActivity;
  screenings: DPIAScreeningResult[];
  onUpdated: () => Promise<void>;
}

const DEFAULT_INPUT: DPIAScreeningInput = {
  evaluation_or_scoring: false,
  automated_decision_legal_effect: false,
  systematic_monitoring: false,
  large_scale: false,
  dataset_matching_or_combining: false,
  vulnerable_subjects: false,
  innovative_tech_or_ai: false,
  prevents_right_or_service: false,
  biometric_or_genetic_identification: false,
  geolocation_tracking: false,
  justification_notes: "",
};

const INPUT_FIELDS: { key: Exclude<keyof DPIAScreeningInput, "justification_notes">; label: string }[] = [
  { key: "evaluation_or_scoring", label: "Evaluación o puntuación / scoring (WP248-01)" },
  { key: "automated_decision_legal_effect", label: "Decisiones automatizadas con efecto jurídico (WP248-02)" },
  { key: "systematic_monitoring", label: "Observación sistemática (WP248-03)" },
  { key: "large_scale", label: "Tratamiento a gran escala (WP248-05)" },
  { key: "dataset_matching_or_combining", label: "Combinación de conjuntos de datos (WP248-06)" },
  { key: "vulnerable_subjects", label: "Interesados vulnerables adicionales (WP248-07)" },
  { key: "innovative_tech_or_ai", label: "Uso innovador o nuevas tecnologías / IA (WP248-08)" },
  { key: "prevents_right_or_service", label: "Impide ejercicio de derecho o servicio (WP248-09)" },
  { key: "biometric_or_genetic_identification", label: "Identificación biométrica o genética (AEPD-02)" },
  { key: "geolocation_tracking", label: "Geolocalización o seguimiento ubicación (AEPD-03)" },
];

const DECISION_LABELS: Record<DPIADecision, string> = {
  pending: "Pendiente DPO",
  confirmed_required: "Confirmada EIPD obligatoria",
  exempted_with_rationale: "Exenta con motivación DPO",
};

export function DpiaScreeningSection({
  activity,
  screenings,
  onUpdated,
}: DpiaScreeningSectionProps) {
  const latest = screenings[0] ?? null;

  const [input, setInput] = useState<DPIAScreeningInput>(DEFAULT_INPUT);
  const [running, setRunning] = useState(false);
  const [runError, setRunError] = useState<string | null>(null);

  const [decidedBy, setDecidedBy] = useState("DPO Interno");
  const [decision, setDecision] = useState<DPIADecision>("confirmed_required");
  const [rationale, setRationale] = useState("");
  const [savingDecision, setSavingDecision] = useState(false);
  const [decisionError, setDecisionError] = useState<string | null>(null);

  useEffect(() => {
    setInput(latest ? { ...latest.input_snapshot } : { ...DEFAULT_INPUT });
    setDecision(
      latest?.dpo_decision && latest.dpo_decision !== "pending"
        ? latest.dpo_decision
        : latest?.outcome === "dpia_required"
          ? "confirmed_required"
          : "exempted_with_rationale",
    );
    setRationale(latest?.dpo_rationale ?? "");
    setRunError(null);
    setDecisionError(null);
  }, [activity.id, latest?.screening_id]);

  const handleEvaluate = async (event: FormEvent) => {
    event.preventDefault();
    setRunning(true);
    setRunError(null);
    try {
      await runDpiaScreening(activity.id, input);
      await onUpdated();
    } catch (err) {
      setRunError(err instanceof Error ? err.message : "No se pudo evaluar el cribado EIPD.");
    } finally {
      setRunning(false);
    }
  };

  const handleDecision = async (event: FormEvent) => {
    event.preventDefault();
    if (!latest) {
      return;
    }
    setDecisionError(null);
    if (decision === "exempted_with_rationale" && rationale.trim().length < 15) {
      setDecisionError("La exención motivada requiere al menos 15 caracteres.");
      return;
    }
    setSavingDecision(true);
    try {
      await saveDpiaDecision(activity.id, latest.screening_id, {
        dpo_decision: decision,
        dpo_rationale: rationale.trim(),
        decided_by: decidedBy.trim() || "DPO Interno",
      });
      await onUpdated();
    } catch (err) {
      setDecisionError(
        err instanceof ApiError ? err.message : "No se pudo guardar la decisión DPO.",
      );
    } finally {
      setSavingDecision(false);
    }
  };

  const latestBadge = getDpiaBadgeMeta(latest);

  return (
    <div className="space-y-5 text-xs">
      <section className="rounded border border-[var(--border)] bg-[var(--bg)] p-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="font-heading text-sm font-semibold text-[var(--text-primary)]">
            Señales heredadas del RAT ({activity.id})
          </h3>
          <StatusBadge tone={latestBadge.tone}>{latestBadge.label}</StatusBadge>
        </div>
        <div className="mt-2 flex flex-wrap gap-1.5">
          <StatusBadge tone={activity.has_special_categories ? "warning" : "neutral"}>
            Art. 9: {activity.has_special_categories ? "Sí (WP248-04)" : "No"}
          </StatusBadge>
          <StatusBadge tone={activity.involves_minors ? "warning" : "neutral"}>
            Menores: {activity.involves_minors ? "Sí (WP248-07)" : "No"}
          </StatusBadge>
          <StatusBadge tone={activity.international_transfers ? "accent" : "neutral"}>
            Transf. Int.: {activity.international_transfers ? "Sí (contexto)" : "No"}
          </StatusBadge>
        </div>
      </section>

      {latest && (
        <section className="space-y-3 rounded border border-[var(--border)] bg-[var(--bg)] p-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <span className="font-mono text-[11px] font-semibold text-[var(--text-primary)]">
                {latest.screening_id}
              </span>
              <span className="ml-2 text-[var(--text-secondary)]">
                {latest.rule_triggered} · {latest.criteria_count} criterio(s) WP248
              </span>
            </div>
            {latest.mandatory_aepd_trigger && (
              <StatusBadge tone="critical">
                <Warning size={12} aria-hidden="true" />
                Disparador AEPD
              </StatusBadge>
            )}
          </div>

          {latest.matched_criteria.length === 0 ? (
            <p className="inline-flex items-center gap-1.5 text-[var(--ok)]">
              <ShieldCheck size={14} aria-hidden="true" />
              Evidencia negativa: 0 criterios WP248/AEPD coincidentes.
            </p>
          ) : (
            <ul className="space-y-1.5">
              {latest.matched_criteria.map((c) => (
                <li
                  key={c.code}
                  className="rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-2"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono font-semibold text-[var(--text-primary)]">
                      {c.code} · {c.label}
                    </span>
                    <StatusBadge
                      tone={c.source === "aepd_mandatory" ? "critical" : "warning"}
                    >
                      {c.source === "aepd_mandatory"
                        ? "Lista AEPD"
                        : c.source === "rat_inherited"
                          ? "Heredado RAT"
                          : "Cribado"}
                    </StatusBadge>
                  </div>
                  <p className="mt-0.5 text-[var(--text-secondary)]">{c.explanation}</p>
                </li>
              ))}
            </ul>
          )}

          <form
            onSubmit={(e) => void handleDecision(e)}
            className="space-y-2 border-t border-[var(--border)] pt-3"
          >
            <div className="flex items-center justify-between">
              <span className="font-semibold text-[var(--text-primary)]">
                Decisión humana del DPO
              </span>
              <span className="text-[11px] text-[var(--text-secondary)]">
                Estado actual: {DECISION_LABELS[latest.dpo_decision]}
              </span>
            </div>
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
              <select
                aria-label="Decisión DPO EIPD"
                value={decision}
                onChange={(e) => setDecision(e.target.value as DPIADecision)}
                className="rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-[var(--text-primary)]"
              >
                <option value="confirmed_required">Confirmar EIPD obligatoria</option>
                <option value="exempted_with_rationale">Exenta con motivación DPO</option>
                <option value="pending">Pendiente de revisión</option>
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
              placeholder="Motivación jurídica del DPO (mín. 15 caracteres si se exime la EIPD)"
              className="w-full rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-[var(--text-primary)]"
            />
            {decisionError && <p className="text-[var(--critical)]">{decisionError}</p>}
            <button
              type="submit"
              disabled={savingDecision}
              className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 font-medium text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
            >
              {savingDecision ? "Guardando..." : "Registrar decisión DPO"}
            </button>
          </form>
        </section>
      )}

      <form
        onSubmit={(e) => void handleEvaluate(e)}
        className="space-y-3 rounded border border-[var(--border)] bg-[var(--bg)] p-3"
      >
        <h3 className="font-heading text-sm font-semibold text-[var(--text-primary)]">
          Nuevo cribado WP248 / Lista AEPD
        </h3>
        <div className="grid grid-cols-1 gap-1.5">
          {INPUT_FIELDS.map(({ key, label }) => (
            <label key={key} className="flex cursor-pointer items-center gap-2 text-[var(--text-primary)]">
              <input
                type="checkbox"
                checked={input[key]}
                onChange={(e) => setInput((prev) => ({ ...prev, [key]: e.target.checked }))}
              />
              <span>{label}</span>
            </label>
          ))}
        </div>
        <textarea
          rows={2}
          value={input.justification_notes}
          onChange={(e) => setInput((prev) => ({ ...prev, justification_notes: e.target.value }))}
          placeholder="Notas contextuales del cribado (sin PII real)"
          className="w-full rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-[var(--text-primary)]"
        />
        {runError && <p className="text-[var(--critical)]">{runError}</p>}
        <button
          type="submit"
          disabled={running}
          className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 font-medium text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
        >
          {running ? "Evaluando..." : "Evaluar y registrar cribado"}
        </button>
      </form>

      {screenings.length > 1 && (
        <section className="space-y-1.5">
          <h3 className="text-[11px] font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
            Histórico append-only ({screenings.length})
          </h3>
          <ul className="space-y-1.5">
            {screenings.map((item) => {
              const meta = getDpiaBadgeMeta(item);
              return (
                <li
                  key={item.screening_id}
                  className="flex items-center justify-between rounded border border-[var(--border)] bg-[var(--bg)] px-3 py-2"
                >
                  <div>
                    <span className="font-mono text-[11px] font-medium text-[var(--text-primary)]">
                      {item.screening_id}
                    </span>
                    <span className="ml-2 text-[11px] tabular-nums text-[var(--text-secondary)]">
                      {item.evaluated_at_utc.slice(0, 19).replace("T", " ")}
                    </span>
                  </div>
                  <StatusBadge tone={meta.tone}>{meta.label}</StatusBadge>
                </li>
              );
            })}
          </ul>
        </section>
      )}
    </div>
  );
}
