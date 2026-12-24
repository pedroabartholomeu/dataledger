import { useEffect, useState, type FormEvent } from "react";
import { X } from "@phosphor-icons/react";

import { ApiError } from "../api/ratClient";
import type { TechnicalControl, TreatmentActivity } from "../types/rat";

interface ActivityFormModalProps {
  open: boolean;
  editingActivity: TreatmentActivity | null;
  draftActivity?: Partial<TreatmentActivity> | null;
  controlsCatalog: Record<string, TechnicalControl>;
  onClose: () => void;
  onSave: (activity: TreatmentActivity) => Promise<void>;
}

function splitCsv(raw: string): string[] {
  return raw
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
}

function todayIso(): string {
  return new Date().toISOString().slice(0, 10);
}

export function ActivityFormModal({
  open,
  editingActivity,
  draftActivity = null,
  controlsCatalog,
  onClose,
  onSave,
}: ActivityFormModalProps) {
  const isEditing = editingActivity !== null;

  const [id, setId] = useState("");
  const [name, setName] = useState("");
  const [department, setDepartment] = useState("");
  const [controllerName, setControllerName] = useState("Organización Demo (FICTICIA)");
  const [controllerContact, setControllerContact] = useState("privacidad@demo.invalid");
  const [purpose, setPurpose] = useState("");
  const [legalBasis, setLegalBasis] = useState("Art. 6.1.b RGPD");
  const [hasSpecialCategories, setHasSpecialCategories] = useState(false);
  const [specialCategoryBasis, setSpecialCategoryBasis] = useState("");
  const [involvesMinors, setInvolvesMinors] = useState(false);
  const [involvesFinancialData, setInvolvesFinancialData] = useState(false);
  const [internationalTransfers, setInternationalTransfers] = useState(false);
  const [transferDestinations, setTransferDestinations] = useState("");
  const [transferMechanism, setTransferMechanism] = useState("");
  const [dataSubjects, setDataSubjects] = useState("");
  const [dataCategories, setDataCategories] = useState("");
  const [recipients, setRecipients] = useState("");
  const [retentionPeriod, setRetentionPeriod] = useState("");
  const [reviewCycleMonths, setReviewCycleMonths] = useState(12);
  const [lastReviewedAt, setLastReviewedAt] = useState(todayIso());
  const [implementedControls, setImplementedControls] = useState<string[]>(["CTRL-RBAC", "CTRL-BACKUP"]);
  const [dpoValidated, setDpoValidated] = useState(false);

  const [submitting, setSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    if (!open) {
      return;
    }
    setErrorMessage(null);
    if (editingActivity) {
      setId(editingActivity.id);
      setName(editingActivity.name);
      setDepartment(editingActivity.department);
      setControllerName(editingActivity.controller_name);
      setControllerContact(editingActivity.controller_contact);
      setPurpose(editingActivity.purpose);
      setLegalBasis(editingActivity.legal_basis);
      setHasSpecialCategories(editingActivity.has_special_categories);
      setSpecialCategoryBasis(editingActivity.special_category_basis ?? "");
      setInvolvesMinors(editingActivity.involves_minors);
      setInvolvesFinancialData(editingActivity.involves_financial_data);
      setInternationalTransfers(editingActivity.international_transfers);
      setTransferDestinations(editingActivity.transfer_destinations.join(", "));
      setTransferMechanism(editingActivity.transfer_mechanism ?? "");
      setDataSubjects(editingActivity.data_subjects.join(", "));
      setDataCategories(editingActivity.data_categories.join(", "));
      setRecipients(editingActivity.recipients.join(", "));
      setRetentionPeriod(editingActivity.retention_period);
      setReviewCycleMonths(editingActivity.review_cycle_months);
      setLastReviewedAt(editingActivity.last_reviewed_at);
      setImplementedControls(editingActivity.implemented_controls);
      setDpoValidated(editingActivity.dpo_validated);
    } else {
      setId(draftActivity?.id ?? "");
      setName(draftActivity?.name ?? "");
      setDepartment(draftActivity?.department ?? "");
      setControllerName(draftActivity?.controller_name ?? "Organización Demo (FICTICIA)");
      setControllerContact(draftActivity?.controller_contact ?? "privacidad@demo.invalid");
      setPurpose(draftActivity?.purpose ?? "");
      setLegalBasis(draftActivity?.legal_basis ?? "Art. 6.1.b RGPD");
      setHasSpecialCategories(draftActivity?.has_special_categories ?? false);
      setSpecialCategoryBasis(draftActivity?.special_category_basis ?? "");
      setInvolvesMinors(draftActivity?.involves_minors ?? false);
      setInvolvesFinancialData(draftActivity?.involves_financial_data ?? false);
      setInternationalTransfers(draftActivity?.international_transfers ?? false);
      setTransferDestinations((draftActivity?.transfer_destinations ?? []).join(", "));
      setTransferMechanism(draftActivity?.transfer_mechanism ?? "");
      setDataSubjects((draftActivity?.data_subjects ?? []).join(", "));
      setDataCategories((draftActivity?.data_categories ?? []).join(", "));
      setRecipients((draftActivity?.recipients ?? []).join(", "));
      setRetentionPeriod(draftActivity?.retention_period ?? "");
      setReviewCycleMonths(draftActivity?.review_cycle_months ?? 12);
      setLastReviewedAt(draftActivity?.last_reviewed_at ?? todayIso());
      setImplementedControls(draftActivity?.implemented_controls ?? ["CTRL-RBAC", "CTRL-BACKUP"]);
      setDpoValidated(draftActivity?.dpo_validated ?? false);
    }
  }, [open, editingActivity, draftActivity]);

  useEffect(() => {
    if (!open) {
      return;
    }
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [open, onClose]);

  if (!open) {
    return null;
  }

  const toggleControl = (controlId: string) => {
    setImplementedControls((prev) =>
      prev.includes(controlId) ? prev.filter((item) => item !== controlId) : [...prev, controlId],
    );
  };

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setSubmitting(true);
    setErrorMessage(null);

    const payload: TreatmentActivity = {
      id: id.trim(),
      name: name.trim(),
      department: department.trim(),
      controller_name: controllerName.trim(),
      controller_contact: controllerContact.trim(),
      purpose_bases: editingActivity?.purpose_bases ?? [],
      purpose: purpose.trim(),
      legal_basis: legalBasis.trim(),
      special_category_basis: hasSpecialCategories ? specialCategoryBasis.trim() || null : null,
      data_subjects: splitCsv(dataSubjects),
      data_categories: splitCsv(dataCategories),
      recipients: splitCsv(recipients),
      has_special_categories: hasSpecialCategories,
      involves_minors: involvesMinors,
      involves_financial_data: involvesFinancialData,
      international_transfers: internationalTransfers,
      transfer_destinations: internationalTransfers ? splitCsv(transferDestinations) : [],
      transfer_mechanism: internationalTransfers ? transferMechanism.trim() || null : null,
      retention_period: retentionPeriod.trim(),
      review_cycle_months: Number(reviewCycleMonths),
      last_reviewed_at: lastReviewedAt,
      implemented_controls: implementedControls,
      control_assessments: editingActivity?.control_assessments ?? [],
      dpo_validated: dpoValidated,
    };

    try {
      await onSave(payload);
      onClose();
    } catch (err) {
      if (err instanceof ApiError) {
        setErrorMessage(err.message);
      } else {
        setErrorMessage("No se pudo guardar el tratamiento.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  const inputClass =
    "mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none";

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
      role="dialog"
      aria-modal="true"
      aria-label={isEditing ? "Editar tratamiento RAT" : "Nuevo tratamiento RAT"}
      onClick={onClose}
    >
      <div
        className="flex max-h-[90vh] w-full max-w-2xl flex-col rounded border border-[var(--border)] bg-[var(--surface)]"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-[var(--border)] px-5 py-3.5">
          <h2 className="font-heading text-lg font-bold text-[var(--text-primary)]">
            {isEditing ? `Editar ${editingActivity.id}` : "Nuevo tratamiento (Art. 30 RGPD)"}
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar formulario"
            className="inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded border border-[var(--border)] text-[var(--text-primary)] hover:bg-[var(--bg)]"
          >
            <X size={16} aria-hidden="true" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="flex-1 space-y-4 overflow-y-auto px-5 py-4 text-xs">
          {errorMessage && (
            <div className="rounded border border-[var(--critical)]/40 bg-[var(--critical)]/10 p-3 text-[var(--critical)]">
              <strong className="font-medium">Validación del servidor:</strong> {errorMessage}
            </div>
          )}

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <label className="block">
              <span className="text-[11px] text-[var(--text-secondary)]">ID</span>
              <input
                type="text"
                required
                disabled={isEditing}
                value={id}
                onChange={(e) => setId(e.target.value)}
                placeholder="RAT-004"
                className={`${inputClass} font-mono disabled:opacity-60`}
              />
            </label>
            <label className="block sm:col-span-2">
              <span className="text-[11px] text-[var(--text-secondary)]">Nombre del tratamiento</span>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                className={inputClass}
              />
            </label>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <label className="block">
              <span className="text-[11px] text-[var(--text-secondary)]">Departamento</span>
              <input type="text" required value={department} onChange={(e) => setDepartment(e.target.value)} className={inputClass} />
            </label>
            <label className="block">
              <span className="text-[11px] text-[var(--text-secondary)]">Base legal (Art. 6 RGPD)</span>
              <input type="text" required value={legalBasis} onChange={(e) => setLegalBasis(e.target.value)} className={inputClass} />
            </label>
          </div>

          <label className="block">
            <span className="text-[11px] text-[var(--text-secondary)]">Finalidad</span>
            <textarea required rows={2} value={purpose} onChange={(e) => setPurpose(e.target.value)} className={inputClass} />
          </label>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <label className="block">
              <span className="text-[11px] text-[var(--text-secondary)]">Responsable</span>
              <input type="text" required value={controllerName} onChange={(e) => setControllerName(e.target.value)} className={inputClass} />
            </label>
            <label className="block">
              <span className="text-[11px] text-[var(--text-secondary)]">Contacto privacidad</span>
              <input type="text" required value={controllerContact} onChange={(e) => setControllerContact(e.target.value)} className={inputClass} />
            </label>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <label className="block">
              <span className="text-[11px] text-[var(--text-secondary)]">Colectivos (coma)</span>
              <input type="text" value={dataSubjects} onChange={(e) => setDataSubjects(e.target.value)} placeholder="Pacientes, Empleados" className={inputClass} />
            </label>
            <label className="block">
              <span className="text-[11px] text-[var(--text-secondary)]">Categorías (coma)</span>
              <input type="text" value={dataCategories} onChange={(e) => setDataCategories(e.target.value)} placeholder="Identificativos, Contacto" className={inputClass} />
            </label>
            <label className="block">
              <span className="text-[11px] text-[var(--text-secondary)]">Destinatarios (coma)</span>
              <input type="text" value={recipients} onChange={(e) => setRecipients(e.target.value)} placeholder="AEAT, Encargados" className={inputClass} />
            </label>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <label className="block sm:col-span-2">
              <span className="text-[11px] text-[var(--text-secondary)]">Plazo de conservación</span>
              <input type="text" value={retentionPeriod} onChange={(e) => setRetentionPeriod(e.target.value)} placeholder="5 años desde el alta (Ley 41/2002)" className={inputClass} />
            </label>
            <label className="block">
              <span className="text-[11px] text-[var(--text-secondary)]">Ciclo revisión (meses)</span>
              <input type="number" min={1} max={60} value={reviewCycleMonths} onChange={(e) => setReviewCycleMonths(Number(e.target.value))} className={`${inputClass} tabular-nums`} />
            </label>
          </div>

          <label className="block max-w-xs">
            <span className="text-[11px] text-[var(--text-secondary)]">Última revisión</span>
            <input type="date" required value={lastReviewedAt} onChange={(e) => setLastReviewedAt(e.target.value)} className={`${inputClass} tabular-nums`} />
          </label>

          <div className="grid grid-cols-1 gap-2 rounded border border-[var(--border)] bg-[var(--bg)] p-3 sm:grid-cols-2">
            <label className="flex cursor-pointer items-center gap-2">
              <input type="checkbox" checked={hasSpecialCategories} onChange={(e) => setHasSpecialCategories(e.target.checked)} />
              <span>Categorías especiales (Art. 9 RGPD)</span>
            </label>
            <label className="flex cursor-pointer items-center gap-2">
              <input type="checkbox" checked={involvesFinancialData} onChange={(e) => setInvolvesFinancialData(e.target.checked)} />
              <span>Datos financieros</span>
            </label>
            <label className="flex cursor-pointer items-center gap-2">
              <input type="checkbox" checked={involvesMinors} onChange={(e) => setInvolvesMinors(e.target.checked)} />
              <span>Afecta a menores</span>
            </label>
            <label className="flex cursor-pointer items-center gap-2">
              <input type="checkbox" checked={internationalTransfers} onChange={(e) => setInternationalTransfers(e.target.checked)} />
              <span>Transferencias internacionales</span>
            </label>
            <label className="flex cursor-pointer items-center gap-2 sm:col-span-2">
              <input type="checkbox" checked={dpoValidated} onChange={(e) => setDpoValidated(e.target.checked)} />
              <span>Marcado como validado por el DPO</span>
            </label>
          </div>

          {hasSpecialCategories && (
            <label className="block">
              <span className="text-[11px] text-[var(--text-secondary)]">Excepción Art. 9.2 RGPD</span>
              <input type="text" value={specialCategoryBasis} onChange={(e) => setSpecialCategoryBasis(e.target.value)} placeholder="Art. 9.2.h RGPD (Asistencia sanitaria)" className={inputClass} />
            </label>
          )}

          {internationalTransfers && (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <label className="block">
                <span className="text-[11px] text-[var(--text-secondary)]">Destinos (coma)</span>
                <input type="text" value={transferDestinations} onChange={(e) => setTransferDestinations(e.target.value)} placeholder="Estados Unidos" className={inputClass} />
              </label>
              <label className="block">
                <span className="text-[11px] text-[var(--text-secondary)]">Mecanismo / salvaguarda</span>
                <input type="text" value={transferMechanism} onChange={(e) => setTransferMechanism(e.target.value)} placeholder="EU-US Data Privacy Framework" className={inputClass} />
              </label>
            </div>
          )}

          <fieldset>
            <legend className="text-[11px] font-medium text-[var(--text-secondary)] uppercase">
              Controles técnicos implementados (Art. 32 / ISO 27001 / ENS)
            </legend>
            <div className="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-2">
              {Object.values(controlsCatalog).map((ctrl) => (
                <label
                  key={ctrl.id}
                  className="flex cursor-pointer items-start gap-2 rounded border border-[var(--border)] bg-[var(--bg)] p-2.5"
                >
                  <input
                    type="checkbox"
                    checked={implementedControls.includes(ctrl.id)}
                    onChange={() => toggleControl(ctrl.id)}
                    className="mt-0.5"
                  />
                  <span>
                    <span className="block font-mono text-[11px] font-medium text-[var(--text-primary)]">{ctrl.id}</span>
                    <span className="block text-[11px] text-[var(--text-secondary)]">
                      ISO {ctrl.iso27001_ref} · ENS {ctrl.ens_ref}
                    </span>
                  </span>
                </label>
              ))}
            </div>
          </fieldset>

          <div className="flex items-center justify-end gap-2 border-t border-[var(--border)] pt-3">
            <button
              type="button"
              onClick={onClose}
              className="cursor-pointer rounded border border-[var(--border)] px-3 py-1.5 text-xs text-[var(--text-primary)] hover:bg-[var(--bg)]"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
            >
              {submitting ? "Guardando..." : isEditing ? "Guardar cambios" : "Crear tratamiento"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
