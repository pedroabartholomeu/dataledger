import { useEffect, useState, type FormEvent } from "react";
import { ShieldCheck, Warning } from "@phosphor-icons/react";

import { runAiActAssessment, saveAiActDecision } from "../api/ratClient";
import type {
  AIActAssessmentInput,
  AIActAssessmentResult,
  AIActDecision,
  AIHighRiskDomain,
  AIRole,
  TreatmentActivity,
} from "../types/rat";
import { getAiActBadgeMeta } from "../utils/metrics";
import { StatusBadge } from "./StatusBadge";

interface AiActAssessmentSectionProps {
  activity: TreatmentActivity;
  assessments: AIActAssessmentResult[];
  onUpdated: () => Promise<void>;
}

const DEFAULT_AI_INPUT: AIActAssessmentInput = {
  uses_ai_system: false,
  ai_system_name: "",
  ai_role: "deployer",
  is_public_authority_or_public_service: false,
  subliminal_or_manipulative_harm: false,
  exploits_vulnerability: false,
  social_scoring: false,
  biometric_categorization_sensitive: false,
  emotion_recognition_workplace_education: false,
  untargeted_facial_scraping: false,
  high_risk_domain: "none",
  profiling_natural_persons: false,
  art6_3_exception_claimed: false,
  direct_human_interaction_chatbot: false,
  generates_synthetic_content_or_deepfakes: false,
  human_oversight_defined: false,
  fria_completed: false,
  notes: "",
};

const ROLE_OPTIONS: { value: AIRole; label: string }[] = [
  { value: "deployer", label: "Responsable del despliegue (Deployer)" },
  { value: "provider", label: "Proveedor (Provider)" },
  { value: "importer_distributor", label: "Importador / Distribuidor" },
];

const DOMAIN_OPTIONS: { value: AIHighRiskDomain; label: string }[] = [
  { value: "none", label: "Ninguno (fuera de Anexo III)" },
  { value: "biometrics", label: "Biometría e identificación" },
  { value: "critical_infrastructure", label: "Infraestructuras críticas" },
  { value: "education_vocational", label: "Educación y formación profesional" },
  { value: "employment_hr_recruitment", label: "Empleo, RRHH y selección" },
  {
    value: "essential_services_credit_insurance",
    label: "Servicios esenciales, crédito o seguros (activa FRIA)",
  },
  { value: "law_enforcement", label: "Fuerzas y cuerpos de seguridad" },
  { value: "migration_asylum", label: "Migración, asilo y control fronterizo" },
  { value: "justice_democracy", label: "Administración de justicia y democracia" },
];

const ART5_FIELDS: {
  key: keyof Pick<
    AIActAssessmentInput,
    | "subliminal_or_manipulative_harm"
    | "exploits_vulnerability"
    | "social_scoring"
    | "biometric_categorization_sensitive"
    | "emotion_recognition_workplace_education"
    | "untargeted_facial_scraping"
  >;
  label: string;
}[] = [
  { key: "subliminal_or_manipulative_harm", label: "Técnicas subliminales o manipuladoras con perjuicio" },
  { key: "exploits_vulnerability", label: "Explotación de vulnerabilidades (edad, discapacidad, etc.)" },
  { key: "social_scoring", label: "Puntuación social (social scoring)" },
  { key: "biometric_categorization_sensitive", label: "Categorización biométrica de atributos sensibles" },
  { key: "emotion_recognition_workplace_education", label: "Reconocimiento emocional en trabajo o educación" },
  { key: "untargeted_facial_scraping", label: "Extracción no dirigida de imágenes faciales" },
];

const DECISION_LABELS: Record<AIActDecision, string> = {
  pending: "Pendiente DPO",
  approved_with_controls: "Aprobado con controles",
  blocked_or_escalated: "Bloqueado / escalado",
};

export function AiActAssessmentSection({
  activity,
  assessments,
  onUpdated,
}: AiActAssessmentSectionProps) {
  const latest = assessments[0] ?? null;

  const [input, setInput] = useState<AIActAssessmentInput>(DEFAULT_AI_INPUT);
  const [running, setRunning] = useState(false);
  const [runError, setRunError] = useState<string | null>(null);

  const [decidedBy, setDecidedBy] = useState("DPO Interno");
  const [decision, setDecision] = useState<AIActDecision>("approved_with_controls");
  const [rationale, setRationale] = useState("");
  const [savingDecision, setSavingDecision] = useState(false);
  const [decisionError, setDecisionError] = useState<string | null>(null);

  useEffect(() => {
    setInput(latest ? { ...latest.input_snapshot } : { ...DEFAULT_AI_INPUT });
    setDecision(
      latest?.dpo_decision && latest.dpo_decision !== "pending"
        ? latest.dpo_decision
        : latest?.risk_tier === "prohibited"
          ? "blocked_or_escalated"
          : "approved_with_controls",
    );
    setRationale(latest?.dpo_rationale ?? "");
    setRunError(null);
    setDecisionError(null);
  }, [activity.id, latest?.assessment_id]);

  const handleEvaluate = async (e: FormEvent) => {
    e.preventDefault();
    setRunning(true);
    setRunError(null);
    try {
      await runAiActAssessment(activity.id, input);
      await onUpdated();
    } catch (err) {
      setRunError(err instanceof Error ? err.message : "No se pudo clasificar el sistema IA.");
    } finally {
      setRunning(false);
    }
  };

  const handleDecision = async (e: FormEvent) => {
    e.preventDefault();
    if (!latest) {
      return;
    }
    if (
      (decision === "approved_with_controls" || decision === "blocked_or_escalated") &&
      rationale.trim().length < 15
    ) {
      setDecisionError("La motivación del DPO requiere al menos 15 caracteres.");
      return;
    }
    setSavingDecision(true);
    setDecisionError(null);
    try {
      await saveAiActDecision(activity.id, latest.assessment_id, {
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

  const badge = getAiActBadgeMeta(latest);

  return (
    <div className="space-y-4">
      <section className="space-y-2 rounded border border-[var(--border)] bg-[var(--bg)] p-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="text-xs font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
            Clasificación determinista EU AI Act (2024/1689)
          </span>
          {badge && <StatusBadge tone={badge.tone}>{badge.label}</StatusBadge>}
        </div>
        {latest ? (
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2 font-mono text-[11px] tabular-nums text-[var(--text-secondary)]">
              <span>{latest.assessment_id}</span>
              <span>· Reglas: {latest.triggered_rules.join(", ")}</span>
              <span>· v{latest.rules_version}</span>
              <span>· {DECISION_LABELS[latest.dpo_decision]}</span>
            </div>
            <p className="text-[var(--text-primary)]">{latest.explanation}</p>
            <div className="flex flex-wrap gap-1.5">
              {latest.fria_required && (
                <StatusBadge tone={latest.input_snapshot.fria_completed ? "ok" : "warning"}>
                  {latest.input_snapshot.fria_completed
                    ? "FRIA Art. 27 completada"
                    : "FRIA Art. 27 obligatoria"}
                </StatusBadge>
              )}
              {latest.dpia_linkage_warning && (
                <StatusBadge tone="critical">Incoherencia EIPD (R-AIA-05)</StatusBadge>
              )}
              {latest.art6_3_exception_overridden && (
                <StatusBadge tone="warning">Art. 6.3 anulado por perfilado</StatusBadge>
              )}
            </div>
            {latest.obligations_checklist.length > 0 && (
              <div className="space-y-1 pt-1">
                <p className="text-[11px] font-medium text-[var(--text-secondary)]">
                  Obligaciones deterministas exigibles:
                </p>
                <ul className="list-disc space-y-0.5 pl-4 text-[11px] text-[var(--text-primary)]">
                  {latest.obligations_checklist.map((ob, idx) => (
                    <li key={idx}>{ob}</li>
                  ))}
                </ul>
              </div>
            )}
            <p className="inline-flex items-center gap-1 text-[11px] text-[var(--text-secondary)]">
              <Warning size={13} aria-hidden="true" />
              Supervisión humana obligatoria antes de desplegar o bloquear el sistema IA.
            </p>
          </div>
        ) : (
          <p className="text-[var(--text-secondary)]">
            Este tratamiento todavía no tiene evaluación EU AI Act registrada.
          </p>
        )}
      </section>

      <form
        onSubmit={(e) => void handleEvaluate(e)}
        className="space-y-3 rounded border border-[var(--border)] bg-[var(--bg)] p-3"
      >
        <h3 className="text-xs font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
          Cuestionario EU AI Act + FRIA (Art. 27)
        </h3>
        <label className="flex cursor-pointer items-center gap-2 font-medium text-[var(--text-primary)]">
          <input
            type="checkbox"
            checked={input.uses_ai_system}
            onChange={(e) => setInput((prev) => ({ ...prev, uses_ai_system: e.target.checked }))}
          />
          Este tratamiento utiliza un sistema de inteligencia artificial
        </label>

        {input.uses_ai_system && (
          <div className="space-y-3">
            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
              <label className="space-y-1">
                <span className="text-[11px] text-[var(--text-secondary)]">Nombre del sistema IA</span>
                <input
                  value={input.ai_system_name}
                  onChange={(e) => setInput((prev) => ({ ...prev, ai_system_name: e.target.value }))}
                  placeholder="Ej. TriajeClínico IA"
                  className="w-full rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-[var(--text-primary)]"
                />
              </label>
              <label className="space-y-1">
                <span className="text-[11px] text-[var(--text-secondary)]">Rol EU AI Act</span>
                <select
                  value={input.ai_role}
                  onChange={(e) =>
                    setInput((prev) => ({ ...prev, ai_role: e.target.value as AIRole }))
                  }
                  className="w-full rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-[var(--text-primary)]"
                >
                  {ROLE_OPTIONS.map((opt) => (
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
                checked={input.is_public_authority_or_public_service}
                onChange={(e) =>
                  setInput((prev) => ({
                    ...prev,
                    is_public_authority_or_public_service: e.target.checked,
                  }))
                }
              />
              Autoridad pública o entidad privada que presta servicio público (FRIA Art. 27)
            </label>

            <div className="space-y-1.5">
              <span className="text-[11px] font-medium text-[var(--text-secondary)]">
                Prácticas prohibidas (Art. 5)
              </span>
              <div className="grid grid-cols-1 gap-1 sm:grid-cols-2">
                {ART5_FIELDS.map(({ key, label }) => (
                  <label key={key} className="flex cursor-pointer items-start gap-2 text-[var(--text-primary)]">
                    <input
                      type="checkbox"
                      className="mt-0.5"
                      checked={input[key]}
                      onChange={(e) => setInput((prev) => ({ ...prev, [key]: e.target.checked }))}
                    />
                    <span>{label}</span>
                  </label>
                ))}
              </div>
            </div>

            <div className="space-y-2">
              <label className="block space-y-1">
                <span className="text-[11px] font-medium text-[var(--text-secondary)]">
                  Dominio de alto riesgo (Anexo III)
                </span>
                <select
                  value={input.high_risk_domain}
                  onChange={(e) =>
                    setInput((prev) => ({
                      ...prev,
                      high_risk_domain: e.target.value as AIHighRiskDomain,
                    }))
                  }
                  className="w-full rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-[var(--text-primary)]"
                >
                  {DOMAIN_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </label>
              <div className="grid grid-cols-1 gap-1 sm:grid-cols-2">
                <label className="flex cursor-pointer items-center gap-2 text-[var(--text-primary)]">
                  <input
                    type="checkbox"
                    checked={input.profiling_natural_persons}
                    onChange={(e) =>
                      setInput((prev) => ({ ...prev, profiling_natural_persons: e.target.checked }))
                    }
                  />
                  Realiza elaboración de perfiles (anula Art. 6.3)
                </label>
                <label className="flex cursor-pointer items-center gap-2 text-[var(--text-primary)]">
                  <input
                    type="checkbox"
                    checked={input.art6_3_exception_claimed}
                    onChange={(e) =>
                      setInput((prev) => ({ ...prev, art6_3_exception_claimed: e.target.checked }))
                    }
                  />
                  Invoca excepción Art. 6.3 (tarea accesoria)
                </label>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-1 sm:grid-cols-2">
              <label className="flex cursor-pointer items-center gap-2 text-[var(--text-primary)]">
                <input
                  type="checkbox"
                  checked={input.direct_human_interaction_chatbot}
                  onChange={(e) =>
                    setInput((prev) => ({
                      ...prev,
                      direct_human_interaction_chatbot: e.target.checked,
                    }))
                  }
                />
                Interacción directa con personas / chatbot (Art. 50)
              </label>
              <label className="flex cursor-pointer items-center gap-2 text-[var(--text-primary)]">
                <input
                  type="checkbox"
                  checked={input.generates_synthetic_content_or_deepfakes}
                  onChange={(e) =>
                    setInput((prev) => ({
                      ...prev,
                      generates_synthetic_content_or_deepfakes: e.target.checked,
                    }))
                  }
                />
                Genera contenido sintético o deepfakes (Art. 50)
              </label>
              <label className="flex cursor-pointer items-center gap-2 text-[var(--text-primary)]">
                <input
                  type="checkbox"
                  checked={input.human_oversight_defined}
                  onChange={(e) =>
                    setInput((prev) => ({ ...prev, human_oversight_defined: e.target.checked }))
                  }
                />
                Supervisión humana efectiva definida (Art. 14)
              </label>
              <label className="flex cursor-pointer items-center gap-2 text-[var(--text-primary)]">
                <input
                  type="checkbox"
                  checked={input.fria_completed}
                  onChange={(e) =>
                    setInput((prev) => ({ ...prev, fria_completed: e.target.checked }))
                  }
                />
                FRIA Art. 27 completada
              </label>
            </div>
          </div>
        )}

        <textarea
          rows={2}
          value={input.notes}
          onChange={(e) => setInput((prev) => ({ ...prev, notes: e.target.value }))}
          placeholder="Notas de clasificación y gobernanza (sin PII real)"
          className="w-full rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-[var(--text-primary)]"
        />
        {runError && <p className="text-[var(--critical)]">{runError}</p>}
        <button
          type="submit"
          disabled={running}
          className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 font-medium text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
        >
          <ShieldCheck size={14} aria-hidden="true" />
          {running ? "Clasificando..." : "Ejecutar clasificación AI Act"}
        </button>
      </form>

      {latest && (
        <form
          onSubmit={(e) => void handleDecision(e)}
          className="space-y-2.5 rounded border border-[var(--border)] bg-[var(--bg)] p-3"
        >
          <h3 className="text-xs font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
            Decisión motivada del DPO sobre {latest.assessment_id}
          </h3>
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            <select
              aria-label="Decisión DPO sobre EU AI Act"
              value={decision}
              onChange={(e) => setDecision(e.target.value as AIActDecision)}
              className="rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-[var(--text-primary)]"
            >
              <option value="pending">Pendiente</option>
              <option value="approved_with_controls">Aprobado con controles</option>
              <option value="blocked_or_escalated">Bloqueado / escalado</option>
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
            placeholder="Motivación jurídica (mín. 15 caracteres para aprobar o bloquear)"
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
          Historial EU AI Act append-only ({assessments.length})
        </h3>
        {assessments.length === 0 ? (
          <p className="text-[var(--text-secondary)]">Sin evaluaciones previas.</p>
        ) : (
          <ul className="space-y-1.5">
            {assessments.map((item) => {
              const rowBadge = getAiActBadgeMeta(item);
              return (
                <li
                  key={item.assessment_id}
                  className="rounded border border-[var(--border)] bg-[var(--bg)] px-3 py-2"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-mono text-[11px] font-medium text-[var(--text-primary)]">
                      {item.assessment_id} · {item.triggered_rules.join(", ")}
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
