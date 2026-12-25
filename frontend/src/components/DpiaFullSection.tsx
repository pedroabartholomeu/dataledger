import { useCallback, useEffect, useState, type FormEvent } from "react";
import { DownloadSimple, WarningCircle } from "@phosphor-icons/react";

import {
  createDpiaFull,
  decideDpiaFull,
  downloadDpiaFullPdf,
  listDpiaFull,
} from "../api/riskClient";
import type { DPIAFullDecision, DPIAFullInput, DPIAFullResult } from "../types/risk";
import type { CapaFormPrefill } from "./CapaFormModal";
import { StatusBadge } from "./StatusBadge";

interface DpiaFullSectionProps {
  activityId: string;
  activityName: string;
  onUpdated: () => Promise<void>;
  onCreateCapa?: (prefill: CapaFormPrefill) => void;
}

const CONTROL_OPTIONS: { id: string; label: string }[] = [
  { id: "encryption_at_rest", label: "Cifrado en reposo" },
  { id: "encryption_in_transit", label: "Cifrado en tránsito" },
  { id: "mfa_enforced", label: "MFA obligatorio" },
  { id: "least_privilege_rbac", label: "RBAC mínimo privilegio" },
  { id: "immutable_backups", label: "Copias inmutables" },
  { id: "access_logging", label: "Registro de accesos" },
  { id: "restore_tested", label: "Restauración probada" },
  { id: "pseudonymization", label: "Seudonimización" },
];

const LEVEL_TONE = {
  low: "ok",
  medium: "accent",
  high: "warning",
  critical: "critical",
} as const;

const LEVEL_LABEL = {
  low: "Bajo",
  medium: "Medio",
  high: "Alto",
  critical: "Crítico",
} as const;

const DEFAULT_INPUT: DPIAFullInput = {
  purpose_necessity_justified: true,
  data_minimization_verified: true,
  retention_proportionate: true,
  subject_rights_mechanisms: true,
  confidentiality: { probability: 3, impact: 3 },
  integrity: { probability: 2, impact: 3 },
  rights_freedoms: { probability: 3, impact: 3 },
  mitigation_controls: ["encryption_in_transit", "access_logging"],
  consultation_notes: "",
};

function RiskMatrix4x4({ inherent, residual }: { inherent: number; residual: number }) {
  const rows = [4, 3, 2, 1];
  const cols = [1, 2, 3, 4];
  return (
    <div className="space-y-1">
      <div className="grid grid-cols-4 gap-0.5 text-center font-mono text-[10px] tabular-nums">
        {rows.map((p) =>
          cols.map((i) => {
            const val = p * i;
            const bg =
              val >= 12
                ? "bg-[var(--critical)]/20 text-[var(--critical)]"
                : val >= 9
                  ? "bg-[var(--warning)]/20 text-[var(--warning)]"
                  : val >= 5
                    ? "bg-[var(--accent)]/15 text-[var(--text-primary)]"
                    : "bg-[var(--ok)]/15 text-[var(--ok)]";
            const isInherent = val === inherent;
            const isResidual = val === residual;
            return (
              <div
                key={`${p}-${i}`}
                className={`rounded px-1 py-1 ${bg} ${
                  isResidual
                    ? "ring-2 ring-[var(--text-primary)] font-bold"
                    : isInherent
                      ? "ring-1 ring-[var(--critical)] font-semibold"
                      : ""
                }`}
              >
                {val}
                {isResidual ? " R" : isInherent ? " I" : ""}
              </div>
            );
          }),
        )}
      </div>
      <p className="text-[10px] text-[var(--text-secondary)]">
        Matriz 4×4 (P×I): <strong>I</strong> = inherente ({inherent}) · <strong>R</strong> = residual ({residual})
      </p>
    </div>
  );
}

export function DpiaFullSection({
  activityId,
  activityName,
  onUpdated,
  onCreateCapa,
}: DpiaFullSectionProps) {
  const [items, setItems] = useState<DPIAFullResult[]>([]);
  const [form, setForm] = useState<DPIAFullInput>(DEFAULT_INPUT);
  const [saving, setSaving] = useState(false);
  const [deciding, setDeciding] = useState(false);
  const [decision, setDecision] = useState<DPIAFullDecision>("approved");
  const [rationale, setRationale] = useState("");
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const data = await listDpiaFull(activityId);
      setItems(data);
    } catch {
      setItems([]);
    }
  }, [activityId]);

  useEffect(() => {
    void load();
  }, [load]);

  const latest = items[0] ?? null;

  const toggleControl = (id: string) => {
    setForm((prev) => ({
      ...prev,
      mitigation_controls: prev.mitigation_controls.includes(id)
        ? prev.mitigation_controls.filter((c) => c !== id)
        : [...prev.mitigation_controls, id],
    }));
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await createDpiaFull(activityId, form);
      await load();
      await onUpdated();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo guardar la EIPD completa.");
    } finally {
      setSaving(false);
    }
  };

  const handleDecision = async () => {
    if (!latest) return;
    setDeciding(true);
    try {
      await decideDpiaFull(activityId, latest.assessment_id, {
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
      {latest && (
        <div className="space-y-3 rounded border border-[var(--border)] bg-[var(--bg)] p-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono font-semibold text-[var(--text-primary)]">
                {latest.assessment_id}
              </span>
              <StatusBadge tone={LEVEL_TONE[latest.inherent_level]}>
                Inherente: {latest.inherent_score}/16 ({LEVEL_LABEL[latest.inherent_level]})
              </StatusBadge>
              <StatusBadge tone={LEVEL_TONE[latest.residual_level]}>
                Residual: {latest.residual_score}/16 ({LEVEL_LABEL[latest.residual_level]})
              </StatusBadge>
            </div>
            <div className="flex items-center gap-1.5">
              {onCreateCapa && latest.prior_consultation_art36_required && (
                <button
                  type="button"
                  onClick={() =>
                    onCreateCapa({
                      source_module: "dpia",
                      source_entity_id: activityId,
                      title: `Iniciar consulta previa AEPD (Art. 36) para ${activityName}`,
                      severity: "critical",
                      owner_role: "DPO",
                    })
                  }
                  className="cursor-pointer rounded border border-[var(--critical)] px-2 py-1 text-[11px] font-medium text-[var(--critical)] hover:bg-[var(--critical)]/10"
                >
                  Crear CAPA
                </button>
              )}
              <button
                type="button"
                onClick={() => void downloadDpiaFullPdf(activityId, latest.assessment_id)}
                className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--surface)] px-2 py-1 text-[11px] font-medium text-[var(--text-primary)] hover:bg-[var(--bg)]"
              >
                <DownloadSimple size={12} aria-hidden="true" />
                PDF
              </button>
            </div>
          </div>

          {latest.prior_consultation_art36_required && (
            <div className="flex items-start gap-2 rounded border border-[var(--critical)]/40 bg-[var(--critical)]/10 p-2 text-[var(--critical)]">
              <WarningCircle size={15} className="mt-0.5 shrink-0" aria-hidden="true" />
              <span>
                <strong>Consulta Previa Art. 36 RGPD obligatoria:</strong> el riesgo residual sigue siendo alto/crítico sin mitigación suficiente.
              </span>
            </div>
          )}

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <RiskMatrix4x4 inherent={latest.inherent_score} residual={latest.residual_score} />
            <div className="space-y-1">
              <p className="font-medium text-[var(--text-primary)]">Reglas: {latest.triggered_rules.join(", ")}</p>
              <p className="text-[11px] text-[var(--text-secondary)]">{latest.explanation}</p>
              <p className="text-[11px] text-[var(--text-secondary)]">
                Decisión DPO: <strong className="text-[var(--text-primary)]">{latest.dpo_decision}</strong>
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 border-t border-[var(--border)] pt-2">
            <select
              value={decision}
              onChange={(e) => setDecision(e.target.value as DPIAFullDecision)}
              className="rounded border border-[var(--border)] bg-[var(--surface)] px-2 py-1 text-[11px] text-[var(--text-primary)]"
            >
              <option value="approved">Aprobada</option>
              <option value="consultation_aepd_initiated">Consulta AEPD iniciada</option>
              <option value="rejected">Rechazada</option>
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
              className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-2.5 py-1 text-[11px] font-medium text-[var(--surface)] disabled:opacity-50"
            >
              {deciding ? "..." : "Registrar"}
            </button>
          </div>
        </div>
      )}

      <form onSubmit={(e) => void handleSubmit(e)} className="space-y-3 rounded border border-[var(--border)] p-3">
        <h3 className="font-heading text-xs font-bold text-[var(--text-primary)]">
          Nueva evaluación EIPD Completa (Art. 35.7)
        </h3>
        <div className="grid grid-cols-2 gap-2">
          {(
            [
              ["purpose_necessity_justified", "Necesidad justificada"],
              ["data_minimization_verified", "Minimización verificada"],
              ["retention_proportionate", "Conservación proporcionada"],
              ["subject_rights_mechanisms", "Mecanismos de derechos"],
            ] as const
          ).map(([key, label]) => (
            <label key={key} className="flex items-center gap-1.5 text-[11px] text-[var(--text-primary)]">
              <input
                type="checkbox"
                checked={form[key]}
                onChange={(e) => setForm((prev) => ({ ...prev, [key]: e.target.checked }))}
              />
              {label}
            </label>
          ))}
        </div>

        <div className="grid grid-cols-3 gap-2">
          {(
            [
              ["confidentiality", "Confidencialidad"],
              ["integrity", "Integridad"],
              ["rights_freedoms", "Derechos/libertades"],
            ] as const
          ).map(([dim, label]) => (
            <div key={dim} className="rounded border border-[var(--border)] bg-[var(--bg)] p-2">
              <p className="mb-1 text-[11px] font-medium text-[var(--text-primary)]">{label}</p>
              <div className="flex gap-1.5">
                <label className="flex-1 text-[10px] text-[var(--text-secondary)]">
                  P
                  <select
                    value={form[dim].probability}
                    onChange={(e) =>
                      setForm((prev) => ({
                        ...prev,
                        [dim]: { ...prev[dim], probability: Number(e.target.value) },
                      }))
                    }
                    className="mt-0.5 w-full rounded border border-[var(--border)] bg-[var(--surface)] px-1 py-0.5 text-[11px]"
                  >
                    {[1, 2, 3, 4].map((v) => (
                      <option key={v} value={v}>{v}</option>
                    ))}
                  </select>
                </label>
                <label className="flex-1 text-[10px] text-[var(--text-secondary)]">
                  I
                  <select
                    value={form[dim].impact}
                    onChange={(e) =>
                      setForm((prev) => ({
                        ...prev,
                        [dim]: { ...prev[dim], impact: Number(e.target.value) },
                      }))
                    }
                    className="mt-0.5 w-full rounded border border-[var(--border)] bg-[var(--surface)] px-1 py-0.5 text-[11px]"
                  >
                    {[1, 2, 3, 4].map((v) => (
                      <option key={v} value={v}>{v}</option>
                    ))}
                  </select>
                </label>
              </div>
            </div>
          ))}
        </div>

        <div>
          <p className="mb-1 text-[11px] font-medium text-[var(--text-primary)]">Controles de mitigación verificados</p>
          <div className="grid grid-cols-2 gap-1.5">
            {CONTROL_OPTIONS.map((ctrl) => (
              <label key={ctrl.id} className="flex items-center gap-1.5 text-[11px] text-[var(--text-secondary)]">
                <input
                  type="checkbox"
                  checked={form.mitigation_controls.includes(ctrl.id)}
                  onChange={() => toggleControl(ctrl.id)}
                />
                {ctrl.label}
              </label>
            ))}
          </div>
        </div>

        {error && <p className="text-[11px] text-[var(--critical)]">{error}</p>}
        <button
          type="submit"
          disabled={saving}
          className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
        >
          {saving ? "Calculando..." : "Evaluar y guardar EIPD"}
        </button>
      </form>
    </div>
  );
}
