import { useState, type FormEvent } from "react";
import { X } from "@phosphor-icons/react";

import type {
  TrainingScope,
  TrainingSessionCreate,
  TrainingSessionRecord,
  TrainingSessionUpdate,
} from "../types/training";

interface TrainingFormModalProps {
  open: boolean;
  editing: TrainingSessionRecord | null;
  onClose: () => void;
  onCreate: (payload: TrainingSessionCreate) => Promise<void>;
  onUpdate: (sessionId: string, payload: TrainingSessionUpdate) => Promise<void>;
}

export function TrainingFormModal({
  open,
  editing,
  onClose,
  onCreate,
  onUpdate,
}: TrainingFormModalProps) {
  const [title, setTitle] = useState(editing?.title ?? "");
  const [targetGroup, setTargetGroup] = useState(editing?.target_group ?? "Toda la plantilla");
  const [scope, setScope] = useState<TrainingScope>(editing?.regulatory_scope ?? "rgpd_lopdgdd");
  const [deliveredAt, setDeliveredAt] = useState(
    (editing?.delivered_at_utc ?? new Date().toISOString().slice(0, 10)).slice(0, 10),
  );
  const [renewalMonths, setRenewalMonths] = useState(editing?.renewal_period_months ?? 12);
  const [nextRenewal, setNextRenewal] = useState((editing?.next_renewal_utc ?? "").slice(0, 10));
  const [attendees, setAttendees] = useState(editing?.attendee_count ?? 0);
  const [headcount, setHeadcount] = useState(editing?.target_headcount ?? 10);
  const [evidenceRef, setEvidenceRef] = useState(editing?.evidence_reference ?? "");
  const notes = editing?.notes ?? "";
  const [saving, setSaving] = useState(false);

  if (!open) return null;

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = {
        title: title.trim(),
        target_group: targetGroup.trim(),
        regulatory_scope: scope,
        delivered_at_utc: deliveredAt,
        renewal_period_months: Number(renewalMonths),
        next_renewal_utc: nextRenewal || null,
        attendee_count: Number(attendees),
        target_headcount: Math.max(1, Number(headcount)),
        evidence_reference: evidenceRef.trim(),
        notes: notes.trim(),
      };
      if (editing) {
        await onUpdate(editing.session_id, payload);
      } else {
        await onCreate(payload);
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
            {editing ? `Editar ${editing.session_id}` : "Nueva sesión de formación (Art. 39.1.b)"}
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
          <div>
            <label className="mb-1 block font-medium">Título de la sesión</label>
            <input
              type="text"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Ej. Concienciación RGPD y phishing"
              className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block font-medium">Colectivo / área (sin PII)</label>
              <input
                type="text"
                required
                value={targetGroup}
                onChange={(e) => setTargetGroup(e.target.value)}
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5"
              />
            </div>
            <div>
              <label className="mb-1 block font-medium">Ámbito normativo</label>
              <select
                value={scope}
                onChange={(e) => setScope(e.target.value as TrainingScope)}
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5"
              >
                <option value="rgpd_lopdgdd">RGPD / LOPDGDD</option>
                <option value="ciberseguridad_phishing">Ciberseguridad / Phishing</option>
                <option value="ens_iso27001">ENS / ISO 27001</option>
                <option value="eu_ai_act">EU AI Act</option>
                <option value="canal_etico">Canal Ético</option>
              </select>
            </div>
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="mb-1 block font-medium">Fecha impartición</label>
              <input
                type="date"
                required
                value={deliveredAt}
                onChange={(e) => setDeliveredAt(e.target.value)}
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5"
              />
            </div>
            <div>
              <label className="mb-1 block font-medium">Ciclo (meses)</label>
              <input
                type="number"
                min={1}
                max={36}
                value={renewalMonths}
                onChange={(e) => setRenewalMonths(Number(e.target.value))}
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 tabular-nums"
              />
            </div>
            <div>
              <label className="mb-1 block font-medium">Próxima renovación</label>
              <input
                type="date"
                value={nextRenewal}
                onChange={(e) => setNextRenewal(e.target.value)}
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5"
              />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block font-medium">Asistentes (agregado)</label>
              <input
                type="number"
                min={0}
                value={attendees}
                onChange={(e) => setAttendees(Number(e.target.value))}
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 tabular-nums"
              />
            </div>
            <div>
              <label className="mb-1 block font-medium">Plantilla objetivo</label>
              <input
                type="number"
                min={1}
                value={headcount}
                onChange={(e) => setHeadcount(Number(e.target.value))}
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 tabular-nums"
              />
            </div>
          </div>
          <div>
            <label className="mb-1 block font-medium">Referencia de evidencia (LMS/acta, sin PII)</label>
            <input
              type="text"
              value={evidenceRef}
              onChange={(e) => setEvidenceRef(e.target.value)}
              placeholder="Ej. LMS-ACTA-2026-09"
              className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 font-mono"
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
              {saving ? "Guardando..." : editing ? "Guardar cambios" : "Registrar sesión"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
