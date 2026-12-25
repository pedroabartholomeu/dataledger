import { useState, type FormEvent } from "react";
import { X } from "@phosphor-icons/react";

import type {
  LifecycleState,
  PrescriptionBasis,
  RetentionCertificateCreate,
  RetentionCertType,
  RetentionScheduleInput,
  RetentionScheduleItem,
} from "../types/retention";

interface RetentionModalProps {
  mode: "schedule" | "certificate";
  item: RetentionScheduleItem | null;
  certType?: RetentionCertType;
  onClose: () => void;
  onSaveSchedule: (activityId: string, payload: RetentionScheduleInput) => Promise<void>;
  onEmitCertificate: (activityId: string, payload: RetentionCertificateCreate) => Promise<void>;
}

const DEFAULT_YEARS: Record<PrescriptionBasis, number> = {
  fiscal_4y: 4,
  civil_5y: 5,
  mercantil_6y: 6,
  laboral_4y: 4,
  administrativo_3y: 3,
  custom: 5,
};

export function RetentionModal({
  mode,
  item,
  certType = "block_art32",
  onClose,
  onSaveSchedule,
  onEmitCertificate,
}: RetentionModalProps) {
  const existing = item?.schedule;
  const [activeLabel, setActiveLabel] = useState(
    existing?.active_period_label ?? item?.retention_period ?? "Relación contractual",
  );
  const [nextBlock, setNextBlock] = useState(
    (existing?.next_block_review_utc ?? "").slice(0, 10),
  );
  const [basis, setBasis] = useState<PrescriptionBasis>(existing?.prescription_basis ?? "civil_5y");
  const [years, setYears] = useState(existing?.prescription_years ?? 5);
  const [scheduledDel, setScheduledDel] = useState(
    (existing?.scheduled_deletion_utc ?? "").slice(0, 10),
  );
  const [state, setState] = useState<LifecycleState>(existing?.lifecycle_state ?? "active");
  const [custodian, setCustodian] = useState(existing?.custodian_role ?? "Legal");
  const [notes, setNotes] = useState(existing?.notes ?? "");

  const [method, setMethod] = useState(
    certType === "block_art32"
      ? "Aislamiento lógico con acceso restringido a Legal"
      : "Borrado lógico y criptográfico verificado",
  );
  const [scope, setScope] = useState(
    item ? `Datos vinculados al tratamiento ${item.activity_id}` : "",
  );
  const [saving, setSaving] = useState(false);

  if (!item) return null;

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      if (mode === "schedule") {
        await onSaveSchedule(item.activity_id, {
          active_period_label: activeLabel.trim(),
          next_block_review_utc: nextBlock || null,
          prescription_basis: basis,
          prescription_years: Number(years),
          scheduled_deletion_utc: scheduledDel || null,
          lifecycle_state: state,
          custodian_role: custodian.trim() || "Legal",
          notes: notes.trim(),
        });
      } else {
        await onEmitCertificate(item.activity_id, {
          cert_type: certType,
          executed_by_role: custodian.trim() || "Legal",
          technical_method: method.trim(),
          scope_summary: scope.trim(),
          notes: notes.trim(),
        });
      }
      onClose();
    } finally {
      setSaving(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 p-4"
      role="dialog"
      aria-modal="true"
    >
      <div className="w-full max-w-lg rounded border border-[var(--border)] bg-[var(--surface)] shadow-lg">
        <div className="flex items-center justify-between border-b border-[var(--border)] px-4 py-3">
          <h2 className="font-heading text-sm font-bold text-[var(--text-primary)]">
            {mode === "schedule"
              ? `Calendario de retención · ${item.activity_id}`
              : certType === "block_art32"
                ? `Emitir Acta de Bloqueo Art. 32 · ${item.activity_id}`
                : `Emitir Acta de Supresión · ${item.activity_id}`}
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar modal"
            className="cursor-pointer rounded p-1 text-[var(--text-secondary)] hover:bg-[var(--bg)]"
          >
            <X size={16} aria-hidden="true" />
          </button>
        </div>

        <form onSubmit={(e) => void handleSubmit(e)} className="space-y-3 p-4 text-xs">
          {mode === "schedule" ? (
            <>
              <div>
                <label className="mb-1 block font-medium">Fase 1: Uso activo</label>
                <input
                  type="text"
                  value={activeLabel}
                  onChange={(e) => setActiveLabel(e.target.value)}
                  className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block font-medium">Próxima revisión de bloqueo</label>
                  <input
                    type="date"
                    value={nextBlock}
                    onChange={(e) => setNextBlock(e.target.value)}
                    className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-medium">Estado</label>
                  <select
                    value={state}
                    onChange={(e) => setState(e.target.value as LifecycleState)}
                    className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5"
                  >
                    <option value="active">Activo</option>
                    <option value="blocked_art32">Bloqueado Art. 32</option>
                    <option value="suppressed_archived">Suprimido / archivado</option>
                  </select>
                </div>
              </div>
              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="mb-1 block font-medium">Prescripción</label>
                  <select
                    value={basis}
                    onChange={(e) => {
                      const next = e.target.value as PrescriptionBasis;
                      setBasis(next);
                      setYears(DEFAULT_YEARS[next]);
                    }}
                    className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5"
                  >
                    <option value="fiscal_4y">Fiscal (4a)</option>
                    <option value="civil_5y">Civil (5a)</option>
                    <option value="mercantil_6y">Mercantil (6a)</option>
                    <option value="laboral_4y">Laboral (4a)</option>
                    <option value="administrativo_3y">Admin. (3a)</option>
                    <option value="custom">Personalizado</option>
                  </select>
                </div>
                <div>
                  <label className="mb-1 block font-medium">Años</label>
                  <input
                    type="number"
                    min={0}
                    max={30}
                    value={years}
                    onChange={(e) => setYears(Number(e.target.value))}
                    className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 tabular-nums"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-medium">Supresión prevista</label>
                  <input
                    type="date"
                    value={scheduledDel}
                    onChange={(e) => setScheduledDel(e.target.value)}
                    className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5"
                  />
                </div>
              </div>
            </>
          ) : (
            <>
              <div>
                <label className="mb-1 block font-medium">Método técnico aplicado</label>
                <input
                  type="text"
                  required
                  value={method}
                  onChange={(e) => setMethod(e.target.value)}
                  className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-medium">Alcance (sin PII real)</label>
                <input
                  type="text"
                  required
                  value={scope}
                  onChange={(e) => setScope(e.target.value)}
                  className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5"
                />
              </div>
            </>
          )}

          <div>
            <label className="mb-1 block font-medium">Rol custodio / ejecutor</label>
            <input
              type="text"
              value={custodian}
              onChange={(e) => setCustodian(e.target.value)}
              className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5"
            />
          </div>
          <div>
            <label className="mb-1 block font-medium">Notas</label>
            <textarea
              rows={2}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5"
            />
          </div>
          <div className="flex justify-end gap-2 border-t border-[var(--border)] pt-3">
            <button
              type="button"
              onClick={onClose}
              className="cursor-pointer rounded border border-[var(--border)] px-3 py-1.5"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={saving}
              className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 font-medium text-[var(--surface)] disabled:opacity-50"
            >
              {saving ? "Guardando..." : mode === "schedule" ? "Guardar calendario" : "Emitir acta y PDF"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
