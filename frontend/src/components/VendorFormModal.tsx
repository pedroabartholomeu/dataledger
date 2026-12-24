import { useEffect, useState, type FormEvent } from "react";
import { Plus, Trash, X } from "@phosphor-icons/react";

import { ApiError } from "../api/ratClient";
import type { EvaluatedActivity } from "../types/rat";
import type { DPAStatus, VendorCriticality, VendorProcessor } from "../types/vendors";
import { CHECKLIST_LABELS, CRITICALITY_LABELS, DPA_LABELS } from "../utils/vendorMetrics";

interface VendorFormModalProps {
  open: boolean;
  editingVendor: VendorProcessor | null;
  ratEntries: EvaluatedActivity[];
  onClose: () => void;
  onSave: (vendor: VendorProcessor, isEditing: boolean) => Promise<void>;
}

function emptyVendor(): VendorProcessor {
  return {
    id: "",
    name: "",
    service_category: "",
    country: "ES",
    processing_locations: ["ES"],
    linked_rat_ids: [],
    dpa_status: "in_negotiation",
    dpa_signed_at: null,
    dpa_review_cycle_months: 12,
    last_assessed_at: new Date().toISOString().slice(0, 10),
    subprocessors: [],
    art28_clauses_checklist: {
      documented_instructions: true,
      confidentiality_commitment: true,
      security_art32: true,
      subprocessor_authorization: false,
      dsar_and_breach_assistance: true,
      breach_notification_hours: 24,
      deletion_or_return_on_exit: true,
      audit_rights: true,
    },
    international_transfer: false,
    transfer_safeguard: null,
    transfer_documentation_ref: null,
    criticality: "medium",
    rules_version: "1.0.0",
  };
}

export function VendorFormModal({
  open,
  editingVendor,
  ratEntries,
  onClose,
  onSave,
}: VendorFormModalProps) {
  const [form, setForm] = useState<VendorProcessor>(emptyVendor());
  const [locationsText, setLocationsText] = useState("ES");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) {
      return;
    }
    setError(null);
    const next = editingVendor
      ? {
          ...editingVendor,
          art28_clauses_checklist: { ...editingVendor.art28_clauses_checklist },
          subprocessors: editingVendor.subprocessors.map((s) => ({ ...s })),
          linked_rat_ids: [...editingVendor.linked_rat_ids],
        }
      : emptyVendor();
    setForm(next);
    setLocationsText(next.processing_locations.join(", "));
  }, [open, editingVendor]);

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

  const toggleRat = (id: string) => {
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
      const locs = locationsText
        .split(",")
        .map((c) => c.trim().toUpperCase())
        .filter(Boolean);
      await onSave(
        {
          ...form,
          id: form.id.trim(),
          name: form.name.trim(),
          service_category: form.service_category.trim(),
          country: form.country.trim().toUpperCase(),
          processing_locations: locs,
          dpa_signed_at: form.dpa_signed_at || null,
          transfer_safeguard: form.transfer_safeguard?.trim() || null,
          transfer_documentation_ref: form.transfer_documentation_ref?.trim() || null,
        },
        Boolean(editingVendor),
      );
      onClose();
    } catch (err) {
      if (err instanceof ApiError) {
        setError(`Error ${err.status}: ${err.message}`);
      } else {
        setError(err instanceof Error ? err.message : "No se pudo guardar el encargado.");
      }
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 p-4" role="dialog" aria-modal="true">
      <div className="flex max-h-[90vh] w-full max-w-2xl flex-col rounded border border-[var(--border)] bg-[var(--surface)]">
        <div className="flex items-center justify-between border-b border-[var(--border)] px-5 py-3.5">
          <h2 className="font-heading text-base font-bold text-[var(--text-primary)]">
            {editingVendor ? `Editar ${editingVendor.id}` : "Nuevo encargado del tratamiento"}
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar formulario de encargado"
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
              <span className="font-medium text-[var(--text-secondary)]">ID *</span>
              <input
                required
                disabled={Boolean(editingVendor)}
                value={form.id}
                onChange={(e) => setForm({ ...form, id: e.target.value })}
                placeholder="VND-004"
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 font-mono text-[var(--text-primary)] disabled:opacity-60"
              />
            </label>
            <label className="space-y-1">
              <span className="font-medium text-[var(--text-secondary)]">Nombre proveedor *</span>
              <input
                required
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                placeholder="Proveedor Cloud S.L."
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-[var(--text-primary)]"
              />
            </label>
            <label className="space-y-1">
              <span className="font-medium text-[var(--text-secondary)]">Categoría servicio *</span>
              <input
                required
                value={form.service_category}
                onChange={(e) => setForm({ ...form, service_category: e.target.value })}
                placeholder="Hosting / SaaS"
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-[var(--text-primary)]"
              />
            </label>
            <div className="grid grid-cols-2 gap-2">
              <label className="space-y-1">
                <span className="font-medium text-[var(--text-secondary)]">País (ISO-2) *</span>
                <input
                  required
                  maxLength={2}
                  value={form.country}
                  onChange={(e) => setForm({ ...form, country: e.target.value.toUpperCase() })}
                  className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 font-mono text-[var(--text-primary)]"
                />
              </label>
              <label className="space-y-1">
                <span className="font-medium text-[var(--text-secondary)]">Criticidad</span>
                <select
                  value={form.criticality}
                  onChange={(e) => setForm({ ...form, criticality: e.target.value as VendorCriticality })}
                  className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-[var(--text-primary)]"
                >
                  {(Object.keys(CRITICALITY_LABELS) as VendorCriticality[]).map((c) => (
                    <option key={c} value={c}>{CRITICALITY_LABELS[c]}</option>
                  ))}
                </select>
              </label>
            </div>
            <label className="space-y-1">
              <span className="font-medium text-[var(--text-secondary)]">Estado DPA</span>
              <select
                value={form.dpa_status}
                onChange={(e) => setForm({ ...form, dpa_status: e.target.value as DPAStatus })}
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-[var(--text-primary)]"
              >
                {(Object.keys(DPA_LABELS) as DPAStatus[]).map((st) => (
                  <option key={st} value={st}>{DPA_LABELS[st]}</option>
                ))}
              </select>
            </label>
            <label className="space-y-1">
              <span className="font-medium text-[var(--text-secondary)]">Fecha firma DPA</span>
              <input
                type="date"
                value={form.dpa_signed_at ?? ""}
                onChange={(e) => setForm({ ...form, dpa_signed_at: e.target.value || null })}
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 tabular-nums text-[var(--text-primary)]"
              />
            </label>
            <label className="space-y-1">
              <span className="font-medium text-[var(--text-secondary)]">Última evaluación *</span>
              <input
                type="date"
                required
                value={form.last_assessed_at}
                onChange={(e) => setForm({ ...form, last_assessed_at: e.target.value })}
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 tabular-nums text-[var(--text-primary)]"
              />
            </label>
            <div className="grid grid-cols-2 gap-2">
              <label className="space-y-1">
                <span className="font-medium text-[var(--text-secondary)]">Ciclo (meses)</span>
                <input
                  type="number"
                  min={1}
                  max={36}
                  value={form.dpa_review_cycle_months}
                  onChange={(e) => setForm({ ...form, dpa_review_cycle_months: Number(e.target.value) })}
                  className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 tabular-nums text-[var(--text-primary)]"
                />
              </label>
              <label className="space-y-1">
                <span className="font-medium text-[var(--text-secondary)]">Brechas (horas)</span>
                <input
                  type="number"
                  min={1}
                  max={168}
                  value={form.art28_clauses_checklist.breach_notification_hours ?? ""}
                  onChange={(e) =>
                    setForm({
                      ...form,
                      art28_clauses_checklist: {
                        ...form.art28_clauses_checklist,
                        breach_notification_hours: e.target.value ? Number(e.target.value) : null,
                      },
                    })
                  }
                  placeholder="<=48"
                  className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 tabular-nums text-[var(--text-primary)]"
                />
              </label>
            </div>
            <label className="space-y-1 sm:col-span-2">
              <span className="font-medium text-[var(--text-secondary)]">Ubicaciones de tratamiento (ISO-2 separadas por coma)</span>
              <input
                value={locationsText}
                onChange={(e) => setLocationsText(e.target.value)}
                placeholder="ES, IE, DE"
                className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 font-mono text-[var(--text-primary)]"
              />
            </label>
          </div>

          <div className="space-y-2 rounded border border-[var(--border)] bg-[var(--bg)] p-3">
            <label className="flex cursor-pointer items-center gap-2 font-medium text-[var(--text-primary)]">
              <input
                type="checkbox"
                checked={form.international_transfer}
                onChange={(e) => setForm({ ...form, international_transfer: e.target.checked })}
              />
              Transferencia internacional de datos (Arts. 44–49 RGPD)
            </label>
            {form.international_transfer && (
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                <input
                  value={form.transfer_safeguard ?? ""}
                  onChange={(e) => setForm({ ...form, transfer_safeguard: e.target.value || null })}
                  placeholder="Salvaguarda (SCC 2021/914, DPF...)"
                  className="rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-[var(--text-primary)]"
                />
                <input
                  value={form.transfer_documentation_ref ?? ""}
                  onChange={(e) => setForm({ ...form, transfer_documentation_ref: e.target.value || null })}
                  placeholder="Referencia TIA / documentación"
                  className="rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-[var(--text-primary)]"
                />
              </div>
            )}
          </div>

          <div className="space-y-1.5 rounded border border-[var(--border)] bg-[var(--bg)] p-3">
            <span className="font-medium text-[var(--text-secondary)]">Checklist cláusulas Art. 28.3 RGPD</span>
            <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
              {CHECKLIST_LABELS.map(({ key, label }) => (
                <label key={key} className="flex cursor-pointer items-center gap-2 text-[var(--text-primary)]">
                  <input
                    type="checkbox"
                    checked={form.art28_clauses_checklist[key]}
                    onChange={(e) =>
                      setForm({
                        ...form,
                        art28_clauses_checklist: {
                          ...form.art28_clauses_checklist,
                          [key]: e.target.checked,
                        },
                      })
                    }
                  />
                  <span>{label}</span>
                </label>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-medium text-[var(--text-secondary)]">Subencargados</span>
              <button
                type="button"
                onClick={() =>
                  setForm({
                    ...form,
                    subprocessors: [...form.subprocessors, { name: "", country: "ES", purpose: "" }],
                  })
                }
                className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] px-2 py-1 text-[11px] text-[var(--text-primary)] hover:bg-[var(--bg)]"
              >
                <Plus size={12} aria-hidden="true" />
                Añadir
              </button>
            </div>
            {form.subprocessors.map((sub, idx) => (
              <div key={idx} className="grid grid-cols-12 gap-1.5">
                <input
                  required
                  value={sub.name}
                  onChange={(e) => {
                    const next = [...form.subprocessors];
                    next[idx] = { ...sub, name: e.target.value };
                    setForm({ ...form, subprocessors: next });
                  }}
                  placeholder="Nombre"
                  className="col-span-4 rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-[var(--text-primary)]"
                />
                <input
                  required
                  maxLength={2}
                  value={sub.country}
                  onChange={(e) => {
                    const next = [...form.subprocessors];
                    next[idx] = { ...sub, country: e.target.value.toUpperCase() };
                    setForm({ ...form, subprocessors: next });
                  }}
                  placeholder="ES"
                  className="col-span-2 rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 font-mono text-[var(--text-primary)]"
                />
                <input
                  required
                  value={sub.purpose}
                  onChange={(e) => {
                    const next = [...form.subprocessors];
                    next[idx] = { ...sub, purpose: e.target.value };
                    setForm({ ...form, subprocessors: next });
                  }}
                  placeholder="Finalidad"
                  className="col-span-5 rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-[var(--text-primary)]"
                />
                <button
                  type="button"
                  onClick={() =>
                    setForm({
                      ...form,
                      subprocessors: form.subprocessors.filter((_, i) => i !== idx),
                    })
                  }
                  className="col-span-1 flex cursor-pointer items-center justify-center rounded border border-[var(--border)] text-[var(--critical)] hover:bg-[var(--critical)]/10"
                >
                  <Trash size={13} aria-hidden="true" />
                </button>
              </div>
            ))}
          </div>

          {ratEntries.length > 0 && (
            <div className="space-y-1.5">
              <span className="font-medium text-[var(--text-secondary)]">Tratamientos RAT vinculados</span>
              <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                {ratEntries.map(({ activity }) => (
                  <label
                    key={activity.id}
                    className="flex cursor-pointer items-center gap-2 rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-[var(--text-primary)]"
                  >
                    <input
                      type="checkbox"
                      checked={form.linked_rat_ids.includes(activity.id)}
                      onChange={() => toggleRat(activity.id)}
                    />
                    <span className="truncate">
                      <strong className="font-mono">{activity.id}</strong> · {activity.name}
                    </span>
                  </label>
                ))}
              </div>
            </div>
          )}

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
              {saving ? "Guardando..." : "Guardar encargado"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
