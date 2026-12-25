import { useCallback, useEffect, useState, type FormEvent } from "react";

import { getToms, saveToms } from "../api/riskClient";
import type { ENSCategory, TOMSControlsInput, TOMSSignal } from "../types/risk";
import type { CapaFormPrefill } from "./CapaFormModal";
import { StatusBadge } from "./StatusBadge";

interface TomsControlsSectionProps {
  activityId: string;
  activityName: string;
  onUpdated: () => Promise<void>;
  onCreateCapa?: (prefill: CapaFormPrefill) => void;
}

const TOMS_FIELDS: { key: keyof Omit<TOMSControlsInput, "ens_category_reference" | "notes">; label: string }[] = [
  { key: "encryption_at_rest", label: "Cifrado en reposo (AES-256 / equivalente)" },
  { key: "encryption_in_transit", label: "Cifrado en tránsito (TLS 1.2/1.3)" },
  { key: "mfa_enforced", label: "MFA obligatorio en accesos privilegiados" },
  { key: "least_privilege_rbac", label: "Control de acceso RBAC de mínimo privilegio" },
  { key: "immutable_backups", label: "Copias de seguridad inmutables / aisladas" },
  { key: "access_logging", label: "Registro y trazabilidad de accesos" },
  { key: "restore_tested", label: "Pruebas periódicas de restauración" },
  { key: "pseudonymization", label: "Seudonimización de datos personales" },
];

const DEFAULT_TOMS: TOMSControlsInput = {
  encryption_at_rest: false,
  encryption_in_transit: false,
  mfa_enforced: false,
  least_privilege_rbac: false,
  immutable_backups: false,
  access_logging: false,
  restore_tested: false,
  pseudonymization: false,
  ens_category_reference: "no_aplica",
  notes: "",
};

export function TomsControlsSection({
  activityId,
  activityName,
  onUpdated,
  onCreateCapa,
}: TomsControlsSectionProps) {
  const [form, setForm] = useState<TOMSControlsInput>(DEFAULT_TOMS);
  const [signals, setSignals] = useState<TOMSSignal[]>([]);
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const res = await getToms(activityId);
      if (res.toms) {
        setForm({
          encryption_at_rest: res.toms.encryption_at_rest,
          encryption_in_transit: res.toms.encryption_in_transit,
          mfa_enforced: res.toms.mfa_enforced,
          least_privilege_rbac: res.toms.least_privilege_rbac,
          immutable_backups: res.toms.immutable_backups,
          access_logging: res.toms.access_logging,
          restore_tested: res.toms.restore_tested,
          pseudonymization: res.toms.pseudonymization,
          ens_category_reference: res.toms.ens_category_reference,
          notes: res.toms.notes,
        });
      }
      setSignals(res.signals);
    } catch {
      setSignals([]);
    }
  }, [activityId]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setSavedMsg(null);
    try {
      const res = await saveToms(activityId, form);
      setSignals(res.signals);
      setSavedMsg("Catálogo TOMs guardado y sellado en el Libro Mayor.");
      await onUpdated();
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-4 text-xs">
      {signals.length > 0 && (
        <div className="space-y-2 rounded border border-[var(--border)] bg-[var(--bg)] p-3">
          <div className="flex items-center justify-between gap-2">
            <p className="font-heading text-xs font-bold text-[var(--text-primary)]">
              Alertas TOMs detectadas ({signals.length})
            </p>
            {onCreateCapa && signals.some((s) => s.severity === "critical") && (
              <button
                type="button"
                onClick={() =>
                  onCreateCapa({
                    source_module: "toms",
                    source_entity_id: activityId,
                    title: `Subsanar brechas TOMs (Art. 32 / ENS) en ${activityName}`,
                    severity: "critical",
                    owner_role: "CISO",
                  })
                }
                className="cursor-pointer rounded border border-[var(--critical)] px-2 py-0.5 text-[11px] font-medium text-[var(--critical)]"
              >
                Crear CAPA
              </button>
            )}
          </div>
          {signals.map((sig, idx) => (
            <div key={`${sig.rule_triggered}-${idx}`} className="flex items-start gap-2 text-[11px]">
              <StatusBadge tone={sig.severity === "critical" ? "critical" : sig.severity === "high" ? "warning" : "accent"}>
                {sig.rule_triggered}
              </StatusBadge>
              <span className="text-[var(--text-secondary)]">
                <strong className="text-[var(--text-primary)]">{sig.legal_ref}:</strong> {sig.explanation}
              </span>
            </div>
          ))}
        </div>
      )}

      <form onSubmit={(e) => void handleSubmit(e)} className="space-y-3 rounded border border-[var(--border)] p-3">
        <div className="flex items-center justify-between gap-2">
          <h3 className="font-heading text-xs font-bold text-[var(--text-primary)]">
            Catálogo TOMs (Art. 32 RGPD / ENS)
          </h3>
          <select
            aria-label="Categoría ENS de referencia"
            value={form.ens_category_reference}
            onChange={(e) =>
              setForm((p) => ({ ...p, ens_category_reference: e.target.value as ENSCategory }))
            }
            className="rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-[11px]"
          >
            <option value="no_aplica">ENS: No aplica</option>
            <option value="basico">ENS: Básico</option>
            <option value="medio">ENS: Medio</option>
            <option value="alto">ENS: Alto</option>
          </select>
        </div>

        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
          {TOMS_FIELDS.map((field) => (
            <label key={field.key} className="flex items-center gap-2 rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-2 text-[11px]">
              <input
                type="checkbox"
                checked={form[field.key]}
                onChange={(e) => setForm((p) => ({ ...p, [field.key]: e.target.checked }))}
              />
              {field.label}
            </label>
          ))}
        </div>

        <textarea
          rows={2}
          value={form.notes}
          onChange={(e) => setForm((p) => ({ ...p, notes: e.target.value }))}
          placeholder="Observaciones técnicas (sin PII real)..."
          className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-[11px]"
        />

        {savedMsg && <p className="text-[11px] text-[var(--ok)]">{savedMsg}</p>}
        <button
          type="submit"
          disabled={saving}
          className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)]"
        >
          {saving ? "Guardando..." : "Guardar TOMs"}
        </button>
      </form>
    </div>
  );
}
