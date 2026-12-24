import { useEffect, useState, type FormEvent } from "react";
import { X } from "@phosphor-icons/react";

import { ApiError } from "../api/ratClient";
import type {
  DSARChannel,
  DSARRequest,
  DSARRightType,
  DSARStatus,
  IdentityStatus,
} from "../types/dsar";
import type { EvaluatedActivity } from "../types/rat";
import { IDENTITY_LABELS, RIGHT_LABELS, STATUS_LABELS } from "../utils/dsarMetrics";

interface DsarFormModalProps {
  open: boolean;
  editingRequest: DSARRequest | null;
  ratEntries: EvaluatedActivity[];
  onClose: () => void;
  onSave: (request: DSARRequest) => Promise<void>;
}

const EMPTY_FORM: DSARRequest = {
  request_id: "",
  requester_ref: "",
  right_type: "access",
  department_assigned: "",
  channel: "web_form",
  received_at: new Date().toISOString().slice(0, 10),
  identity_status: "pending",
  identity_verified_at: null,
  status: "received",
  extended: false,
  extension_notified_at: null,
  extension_reason: null,
  responded_at: null,
  refusal_basis: null,
  linked_rat_ids: [],
  lodge_lock_art32_lopdgdd: false,
  summary_note: "",
  rules_version: "1.0.0",
};

export function DsarFormModal({
  open,
  editingRequest,
  ratEntries,
  onClose,
  onSave,
}: DsarFormModalProps) {
  const [form, setForm] = useState<DSARRequest>(EMPTY_FORM);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) {
      return;
    }
    setError(null);
    setForm(editingRequest ? { ...editingRequest } : { ...EMPTY_FORM });
  }, [open, editingRequest]);

  useEffect(() => {
    if (!open) {
      return;
    }
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [open, onClose]);

  if (!open) {
    return null;
  }

  const toggleRatId = (id: string) => {
    setForm((prev) => ({
      ...prev,
      linked_rat_ids: prev.linked_rat_ids.includes(id)
        ? prev.linked_rat_ids.filter((item) => item !== id)
        : [...prev.linked_rat_ids, id],
    }));
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await onSave({
        ...form,
        request_id: form.request_id.trim(),
        requester_ref: form.requester_ref.trim(),
        department_assigned: form.department_assigned.trim(),
        identity_verified_at: form.identity_verified_at || null,
        extension_notified_at: form.extended ? form.extension_notified_at || null : null,
        extension_reason: form.extended ? form.extension_reason?.trim() || null : null,
        responded_at: form.responded_at || null,
        refusal_basis: form.status === "refused" ? form.refusal_basis?.trim() || null : null,
        summary_note: form.summary_note.trim(),
      });
      onClose();
    } catch (err) {
      if (err instanceof ApiError) {
        setError(`Error ${err.status}: ${err.message}`);
      } else {
        setError(err instanceof Error ? err.message : "No se pudo guardar la solicitud DSAR.");
      }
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
      <div className="flex max-h-[90vh] w-full max-w-2xl flex-col rounded border border-[var(--border)] bg-[var(--surface)]">
        <div className="flex items-center justify-between border-b border-[var(--border)] px-5 py-3.5">
          <h2 className="font-heading text-base font-bold text-[var(--text-primary)]">
            {editingRequest ? `Editar ${editingRequest.request_id}` : "Nueva solicitud DSAR"}
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar formulario DSAR"
            className="cursor-pointer rounded border border-[var(--border)] p-1 text-[var(--text-primary)] hover:bg-[var(--bg)]"
          >
            <X size={16} aria-hidden="true" />
          </button>
        </div>

        <form onSubmit={(e) => void handleSubmit(e)} className="flex-1 space-y-4 overflow-y-auto px-5 py-4 text-xs">
          {error && (
            <div className="rounded border border-[var(--critical)]/40 bg-[var(--critical)]/10 px-3 py-2 text-[var(--critical)]">
              {error}
            </div>
          )}

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <label className="space-y-1">
              <span className="font-medium text-[var(--text-secondary)]">ID solicitud *</span>
              <input
                required
                disabled={Boolean(editingRequest)}
                value={form.request_id}
                onChange={(e) => setForm({ ...form, request_id: e.target.value })}
                placeholder="DSAR-005"
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 font-mono text-[var(--text-primary)] disabled:opacity-60"
              />
            </label>
            <label className="space-y-1">
              <span className="font-medium text-[var(--text-secondary)]">Ref. titular pseudonimizada *</span>
              <input
                required
                value={form.requester_ref}
                onChange={(e) => setForm({ ...form, requester_ref: e.target.value })}
                placeholder="TIT-2026-0099"
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-[var(--text-primary)]"
              />
            </label>
            <label className="space-y-1">
              <span className="font-medium text-[var(--text-secondary)]">Derecho ARSOPOL</span>
              <select
                value={form.right_type}
                onChange={(e) => setForm({ ...form, right_type: e.target.value as DSARRightType })}
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-[var(--text-primary)]"
              >
                {(Object.keys(RIGHT_LABELS) as DSARRightType[]).map((right) => (
                  <option key={right} value={right}>
                    {RIGHT_LABELS[right]}
                  </option>
                ))}
              </select>
            </label>
            <label className="space-y-1">
              <span className="font-medium text-[var(--text-secondary)]">Departamento asignado *</span>
              <input
                required
                value={form.department_assigned}
                onChange={(e) => setForm({ ...form, department_assigned: e.target.value })}
                placeholder="Atención al Cliente"
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-[var(--text-primary)]"
              />
            </label>
            <label className="space-y-1">
              <span className="font-medium text-[var(--text-secondary)]">Canal</span>
              <select
                value={form.channel}
                onChange={(e) => setForm({ ...form, channel: e.target.value as DSARChannel })}
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-[var(--text-primary)]"
              >
                <option value="web_form">Formulario web</option>
                <option value="email">Correo electrónico</option>
                <option value="postal">Postal</option>
                <option value="in_person">Presencial</option>
              </select>
            </label>
            <label className="space-y-1">
              <span className="font-medium text-[var(--text-secondary)]">Estado</span>
              <select
                value={form.status}
                onChange={(e) => setForm({ ...form, status: e.target.value as DSARStatus })}
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-[var(--text-primary)]"
              >
                {(Object.keys(STATUS_LABELS) as DSARStatus[]).map((status) => (
                  <option key={status} value={status}>
                    {STATUS_LABELS[status]}
                  </option>
                ))}
              </select>
            </label>
            <label className="space-y-1">
              <span className="font-medium text-[var(--text-secondary)]">Fecha de recepción *</span>
              <input
                type="date"
                required
                value={form.received_at}
                onChange={(e) => setForm({ ...form, received_at: e.target.value })}
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 tabular-nums text-[var(--text-primary)]"
              />
            </label>
            <label className="space-y-1">
              <span className="font-medium text-[var(--text-secondary)]">Fecha de respuesta</span>
              <input
                type="date"
                value={form.responded_at ?? ""}
                onChange={(e) => setForm({ ...form, responded_at: e.target.value || null })}
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 tabular-nums text-[var(--text-primary)]"
              />
            </label>
            <label className="space-y-1">
              <span className="font-medium text-[var(--text-secondary)]">Verificación de identidad</span>
              <select
                value={form.identity_status}
                onChange={(e) =>
                  setForm({ ...form, identity_status: e.target.value as IdentityStatus })
                }
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-[var(--text-primary)]"
              >
                {(Object.keys(IDENTITY_LABELS) as IdentityStatus[]).map((st) => (
                  <option key={st} value={st}>
                    {IDENTITY_LABELS[st]}
                  </option>
                ))}
              </select>
            </label>
            <label className="space-y-1">
              <span className="font-medium text-[var(--text-secondary)]">Identidad verificada el</span>
              <input
                type="date"
                value={form.identity_verified_at ?? ""}
                onChange={(e) =>
                  setForm({ ...form, identity_verified_at: e.target.value || null })
                }
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 tabular-nums text-[var(--text-primary)]"
              />
            </label>
          </div>

          <div className="space-y-2 rounded border border-[var(--border)] bg-[var(--bg)] p-3">
            <label className="flex cursor-pointer items-center gap-2 font-medium text-[var(--text-primary)]">
              <input
                type="checkbox"
                checked={form.extended}
                onChange={(e) => setForm({ ...form, extended: e.target.checked })}
              />
              Prórroga de 2 meses (Art. 12.3 RGPD)
            </label>
            {form.extended && (
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                <input
                  type="date"
                  value={form.extension_notified_at ?? ""}
                  onChange={(e) =>
                    setForm({ ...form, extension_notified_at: e.target.value || null })
                  }
                  aria-label="Fecha notificación prórroga"
                  className="rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 tabular-nums text-[var(--text-primary)]"
                />
                <input
                  type="text"
                  value={form.extension_reason ?? ""}
                  onChange={(e) => setForm({ ...form, extension_reason: e.target.value || null })}
                  placeholder="Motivo de complejidad / volumen"
                  className="rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-[var(--text-primary)]"
                />
              </div>
            )}
          </div>

          {form.status === "refused" && (
            <label className="block space-y-1">
              <span className="font-medium text-[var(--text-secondary)]">
                Base legal de denegación (Art. 12.5 / 17.3 RGPD)
              </span>
              <input
                type="text"
                value={form.refusal_basis ?? ""}
                onChange={(e) => setForm({ ...form, refusal_basis: e.target.value || null })}
                placeholder="Obligación legal de conservación fiscal..."
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-[var(--text-primary)]"
              />
            </label>
          )}

          {form.right_type === "erasure" && (
            <label className="flex cursor-pointer items-center gap-2 rounded border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-[var(--text-primary)]">
              <input
                type="checkbox"
                checked={form.lodge_lock_art32_lopdgdd}
                onChange={(e) =>
                  setForm({ ...form, lodge_lock_art32_lopdgdd: e.target.checked })
                }
              />
              Bloqueo de datos aplicado (Art. 32 LOPDGDD)
            </label>
          )}

          {ratEntries.length > 0 && (
            <div className="space-y-1.5">
              <span className="font-medium text-[var(--text-secondary)]">
                Actividades RAT vinculadas
              </span>
              <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                {ratEntries.map(({ activity }) => (
                  <label
                    key={activity.id}
                    className="flex cursor-pointer items-center gap-2 rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-[var(--text-primary)]"
                  >
                    <input
                      type="checkbox"
                      checked={form.linked_rat_ids.includes(activity.id)}
                      onChange={() => toggleRatId(activity.id)}
                    />
                    <span className="truncate">
                      <strong className="font-mono">{activity.id}</strong> · {activity.name}
                    </span>
                  </label>
                ))}
              </div>
            </div>
          )}

          <label className="block space-y-1">
            <span className="font-medium text-[var(--text-secondary)]">Resumen sin PII</span>
            <textarea
              rows={2}
              value={form.summary_note}
              onChange={(e) => setForm({ ...form, summary_note: e.target.value })}
              placeholder="Descripción técnica de la solicitud sin incluir datos personales reales."
              className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-[var(--text-primary)]"
            />
          </label>

          <div className="flex justify-end gap-2 border-t border-[var(--border)] pt-3">
            <button
              type="button"
              onClick={onClose}
              className="cursor-pointer rounded border border-[var(--border)] bg-[var(--surface)] px-3 py-1.5 font-medium text-[var(--text-primary)] hover:bg-[var(--bg)]"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={saving}
              className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 font-medium text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
            >
              {saving ? "Guardando..." : "Guardar solicitud"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
