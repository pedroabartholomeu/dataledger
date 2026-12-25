import { useState, type FormEvent } from "react";
import { X } from "@phosphor-icons/react";

import type {
  CAPAAction,
  CAPAActionCreate,
  CAPAActionUpdate,
  CAPASeverity,
  CAPASourceModule,
  CAPAStatus,
} from "../types/capa";

export interface CapaFormPrefill {
  title?: string;
  description?: string;
  source_module?: CAPASourceModule;
  source_entity_id?: string;
  severity?: CAPASeverity;
  owner_role?: string;
  due_date_utc?: string;
  evidence_note?: string;
}

interface CapaFormModalProps {
  open: boolean;
  editing: CAPAAction | null;
  prefill: CapaFormPrefill | null;
  onClose: () => void;
  onCreate: (payload: CAPAActionCreate) => Promise<void>;
  onUpdate: (capaId: string, payload: CAPAActionUpdate) => Promise<void>;
}

const SOURCE_OPTIONS: { value: CAPASourceModule; label: string }[] = [
  { value: "manual", label: "Manual" },
  { value: "rat", label: "RAT Vivo" },
  { value: "dpia", label: "EIPD (Art. 35/36)" },
  { value: "lia", label: "LIA (Art. 6.1.f)" },
  { value: "toms", label: "TOMs (Art. 32 / ENS)" },
  { value: "ai_act", label: "EU AI Act" },
  { value: "vendors", label: "Proveedores (Art. 28)" },
  { value: "tia", label: "TIA (Schrems II)" },
  { value: "nis2", label: "Seguridad NIS2" },
  { value: "incidents", label: "SOC ↔ DPO" },
  { value: "dsar", label: "DSAR / ARSOPOL" },
  { value: "retention", label: "Retención (Art. 32)" },
  { value: "training", label: "Formación (Art. 39)" },
];

export function CapaFormModal({
  open,
  editing,
  prefill,
  onClose,
  onCreate,
  onUpdate,
}: CapaFormModalProps) {
  const [title, setTitle] = useState(editing?.title ?? prefill?.title ?? "");
  const [description, setDescription] = useState(
    editing?.description ?? prefill?.description ?? "",
  );
  const [sourceModule, setSourceModule] = useState<CAPASourceModule>(
    editing?.source_module ?? prefill?.source_module ?? "manual",
  );
  const [sourceEntityId, setSourceEntityId] = useState(
    editing?.source_entity_id ?? prefill?.source_entity_id ?? "MANUAL",
  );
  const [severity, setSeverity] = useState<CAPASeverity>(
    editing?.severity ?? prefill?.severity ?? "medium",
  );
  const [status, setStatus] = useState<CAPAStatus>(editing?.status ?? "open");
  const [ownerRole, setOwnerRole] = useState(
    editing?.owner_role ?? prefill?.owner_role ?? "DPO",
  );
  const [dueDate, setDueDate] = useState(
    (editing?.due_date_utc ?? prefill?.due_date_utc ?? "").slice(0, 10),
  );
  const [evidenceNote, setEvidenceNote] = useState(
    editing?.evidence_note ?? prefill?.evidence_note ?? "",
  );
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!open) {
    return null;
  }

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (title.trim().length < 3) {
      setError("El título debe tener al menos 3 caracteres.");
      return;
    }
    setSaving(true);
    setError(null);
    const dueIso = dueDate ? `${dueDate}T00:00:00Z` : null;
    try {
      if (editing) {
        await onUpdate(editing.capa_id, {
          title: title.trim(),
          description: description.trim(),
          severity,
          status,
          owner_role: ownerRole.trim(),
          due_date_utc: dueIso,
          evidence_note: evidenceNote.trim(),
        });
      } else {
        await onCreate({
          title: title.trim(),
          description: description.trim(),
          source_module: sourceModule,
          source_entity_id: sourceEntityId.trim() || "MANUAL",
          severity,
          owner_role: ownerRole.trim() || "DPO",
          due_date_utc: dueIso,
          evidence_note: evidenceNote.trim(),
        });
      }
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo guardar la acción CAPA.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 p-4"
      role="dialog"
      aria-modal="true"
      aria-label={editing ? `Editar ${editing.capa_id}` : "Nueva acción CAPA"}
    >
      <div className="w-full max-w-lg rounded border border-[var(--border)] bg-[var(--surface)] shadow-lg">
        <div className="flex items-center justify-between border-b border-[var(--border)] px-4 py-3">
          <h2 className="font-heading text-sm font-bold text-[var(--text-primary)]">
            {editing ? `Editar ${editing.capa_id}` : "Nueva Acción CAPA"}
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar modal"
            className="cursor-pointer rounded p-1 text-[var(--text-secondary)] hover:bg-[var(--bg)] hover:text-[var(--text-primary)]"
          >
            <X size={16} aria-hidden="true" />
          </button>
        </div>

        <form onSubmit={(e) => void handleSubmit(e)} className="space-y-3 p-4 text-xs">
          <div>
            <label className="mb-1 block font-medium text-[var(--text-primary)]">Título</label>
            <input
              type="text"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Ej. Regularizar anexo Art. 28 con proveedor cloud"
              className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-[var(--text-primary)]"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block font-medium text-[var(--text-primary)]">Módulo origen</label>
              <select
                value={sourceModule}
                disabled={Boolean(editing)}
                onChange={(e) => setSourceModule(e.target.value as CAPASourceModule)}
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-[var(--text-primary)] disabled:opacity-60"
              >
                {SOURCE_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block font-medium text-[var(--text-primary)]">Entidad origen</label>
              <input
                type="text"
                disabled={Boolean(editing)}
                value={sourceEntityId}
                onChange={(e) => setSourceEntityId(e.target.value)}
                placeholder="RAT-001 / VND-003"
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 font-mono text-[var(--text-primary)] disabled:opacity-60"
              />
            </div>
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="mb-1 block font-medium text-[var(--text-primary)]">Severidad</label>
              <select
                value={severity}
                onChange={(e) => setSeverity(e.target.value as CAPASeverity)}
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-[var(--text-primary)]"
              >
                <option value="critical">Crítica</option>
                <option value="high">Alta</option>
                <option value="medium">Media</option>
                <option value="low">Baja</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block font-medium text-[var(--text-primary)]">Rol responsable</label>
              <input
                type="text"
                value={ownerRole}
                onChange={(e) => setOwnerRole(e.target.value)}
                placeholder="DPO / CISO / Legal"
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-[var(--text-primary)]"
              />
            </div>
            <div>
              <label className="mb-1 block font-medium text-[var(--text-primary)]">Vencimiento</label>
              <input
                type="date"
                value={dueDate}
                onChange={(e) => setDueDate(e.target.value)}
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-[var(--text-primary)]"
              />
            </div>
          </div>

          {editing && (
            <div>
              <label className="mb-1 block font-medium text-[var(--text-primary)]">Estado</label>
              <select
                value={status}
                onChange={(e) => setStatus(e.target.value as CAPAStatus)}
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-[var(--text-primary)]"
              >
                <option value="open">Abierta</option>
                <option value="in_progress">En curso</option>
                <option value="verified_closed">Verificada y cerrada</option>
              </select>
            </div>
          )}

          <div>
            <label className="mb-1 block font-medium text-[var(--text-primary)]">Descripción</label>
            <textarea
              rows={2}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-[var(--text-primary)]"
            />
          </div>

          <div>
            <label className="mb-1 block font-medium text-[var(--text-primary)]">
              Nota de evidencia (sin PII real)
            </label>
            <textarea
              rows={2}
              value={evidenceNote}
              onChange={(e) => setEvidenceNote(e.target.value)}
              className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-[var(--text-primary)]"
            />
          </div>

          {error && <p className="text-xs text-[var(--critical)]">{error}</p>}

          <div className="flex justify-end gap-2 border-t border-[var(--border)] pt-3">
            <button
              type="button"
              onClick={onClose}
              className="cursor-pointer rounded border border-[var(--border)] bg-[var(--bg)] px-3 py-1.5 font-medium text-[var(--text-primary)] hover:bg-[var(--surface)]"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={saving}
              className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 font-medium text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
            >
              {saving ? "Guardando..." : editing ? "Guardar cambios" : "Crear CAPA"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
