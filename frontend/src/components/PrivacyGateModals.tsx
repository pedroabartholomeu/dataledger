import { X } from "@phosphor-icons/react";

import type {
  LegalBasisCandidate,
  PrivacyGateAssessment,
  PrivacyGateInput,
} from "../types/privacyGate";

const LEGAL_BASIS_OPTIONS: { value: LegalBasisCandidate; label: string }[] = [
  { value: "contract", label: "Contrato (Art. 6.1.b)" },
  { value: "legal_obligation", label: "Obligación legal (Art. 6.1.c)" },
  { value: "consent", label: "Consentimiento (Art. 6.1.a)" },
  { value: "legitimate_interest", label: "Interés legítimo (Art. 6.1.f)" },
  { value: "public_interest", label: "Interés público (Art. 6.1.e)" },
];

interface PrivacyGateCreateModalProps {
  form: PrivacyGateInput;
  submitting: boolean;
  onChange: (next: PrivacyGateInput) => void;
  onSubmit: (e: React.FormEvent) => void;
  onClose: () => void;
}

export function PrivacyGateCreateModal({
  form,
  submitting,
  onChange,
  onSubmit,
  onClose,
}: PrivacyGateCreateModalProps) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <form
        onSubmit={onSubmit}
        className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded border border-[var(--border)] bg-[var(--surface)] p-5 shadow-lg"
      >
        <div className="flex items-center justify-between border-b border-[var(--border)] pb-3">
          <h3 className="font-heading text-sm font-bold text-[var(--text-primary)]">
            Nueva evaluación Privacy Gate (Art. 25 RGPD)
          </h3>
          <button type="button" onClick={onClose} className="cursor-pointer">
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
              onChange={(e) => onChange({ ...form, project_name: e.target.value })}
              className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs text-[var(--text-primary)]"
            />
          </label>
          <label className="text-xs">
            <span className="text-[var(--text-secondary)]">Área de negocio *</span>
            <input
              required
              minLength={2}
              value={form.business_area}
              onChange={(e) => onChange({ ...form, business_area: e.target.value })}
              className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs text-[var(--text-primary)]"
            />
          </label>
          <label className="text-xs sm:col-span-2">
            <span className="text-[var(--text-secondary)]">Descripción breve (sin PII)</span>
            <textarea
              rows={2}
              value={form.summary}
              onChange={(e) => onChange({ ...form, summary: e.target.value })}
              className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs text-[var(--text-primary)]"
            />
          </label>
          <label className="text-xs">
            <span className="text-[var(--text-secondary)]">Base legitimadora candidata</span>
            <select
              value={form.legal_basis_candidate}
              onChange={(e) =>
                onChange({ ...form, legal_basis_candidate: e.target.value as LegalBasisCandidate })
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
              onChange={(e) => onChange({ ...form, target_launch_utc: e.target.value })}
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
                onChange={(e) => onChange({ ...form, [field]: e.target.checked })}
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
                onChange={(e) => onChange({ ...form, vendor_name_candidate: e.target.value })}
                className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs text-[var(--text-primary)]"
              />
            </label>
            <label className="text-xs">
              <span className="text-[var(--text-secondary)]">País ISO-2 del proveedor</span>
              <input
                maxLength={2}
                value={form.vendor_country_code}
                onChange={(e) =>
                  onChange({ ...form, vendor_country_code: e.target.value.toUpperCase() })
                }
                className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 font-mono text-xs text-[var(--text-primary)]"
              />
            </label>
          </div>
        )}

        <div className="mt-4 flex justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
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
  );
}

interface PrivacyGateDecisionModalProps {
  target: PrivacyGateAssessment;
  decisionValue: "approved_to_launch" | "blocked_pending_remediation";
  decisionRationale: string;
  onDecisionChange: (value: "approved_to_launch" | "blocked_pending_remediation") => void;
  onRationaleChange: (value: string) => void;
  onSubmit: (e: React.FormEvent) => void;
  onClose: () => void;
}

export function PrivacyGateDecisionModal({
  target,
  decisionValue,
  decisionRationale,
  onDecisionChange,
  onRationaleChange,
  onSubmit,
  onClose,
}: PrivacyGateDecisionModalProps) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <form
        onSubmit={onSubmit}
        className="w-full max-w-md rounded border border-[var(--border)] bg-[var(--surface)] p-5 shadow-lg"
      >
        <h3 className="font-heading text-sm font-bold text-[var(--text-primary)]">
          Decisión DPO — {target.gate_id}
        </h3>
        <label className="mt-3 block text-xs">
          <span className="text-[var(--text-secondary)]">Resolución</span>
          <select
            value={decisionValue}
            onChange={(e) =>
              onDecisionChange(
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
            onChange={(e) => onRationaleChange(e.target.value)}
            className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs text-[var(--text-primary)]"
          />
        </label>
        <div className="mt-4 flex justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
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
  );
}
