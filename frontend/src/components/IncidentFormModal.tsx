import { useEffect, useState, type FormEvent } from "react";
import { X } from "@phosphor-icons/react";

import { ApiError } from "../api/ratClient";
import type { ContainmentStatus, SecurityIncidentTicket } from "../types/incidents";
import type { EvaluatedActivity } from "../types/rat";

interface IncidentFormModalProps {
  open: boolean;
  editingTicket: SecurityIncidentTicket | null;
  ratEntries: EvaluatedActivity[];
  onClose: () => void;
  onSave: (ticket: SecurityIncidentTicket) => Promise<void>;
}

function toDatetimeLocal(iso: string | null | undefined): string {
  if (!iso) {
    return "";
  }
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) {
    return "";
  }
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

function fromDatetimeLocal(val: string): string | null {
  if (!val.trim()) {
    return null;
  }
  const parsed = new Date(val);
  return Number.isNaN(parsed.getTime()) ? null : parsed.toISOString();
}

export function IncidentFormModal({
  open,
  editingTicket,
  ratEntries,
  onClose,
  onSave,
}: IncidentFormModalProps) {
  const isEditing = editingTicket !== null;

  const [incidentId, setIncidentId] = useState("");
  const [title, setTitle] = useState("");
  const [sourceSystem, setSourceSystem] = useState("SIEM / SOC");
  const [containmentStatus, setContainmentStatus] = useState<ContainmentStatus>("investigating");
  const [detectedAt, setDetectedAt] = useState(() => toDatetimeLocal(new Date().toISOString()));
  const [rgpdAwarenessAt, setRgpdAwarenessAt] = useState("");
  const [nis2AwarenessAt, setNis2AwarenessAt] = useState("");
  const [estimatedSubjects, setEstimatedSubjects] = useState(0);
  const [categories, setCategories] = useState("Identificativos");
  const [linkedRatIds, setLinkedRatIds] = useState<string[]>([]);
  const [technicalSummary, setTechnicalSummary] = useState("");

  const [entityInNis2, setEntityInNis2] = useState(true);
  const [significantDisruption, setSignificantDisruption] = useState(false);
  const [affectsPersonalData, setAffectsPersonalData] = useState(true);
  const [hasArt9, setHasArt9] = useState(false);
  const [involvesMinors, setInvolvesMinors] = useState(false);
  const [involvesFinancial, setInvolvesFinancial] = useState(false);
  const [maliciousIntent, setMaliciousIntent] = useState(false);

  const [confidentiality, setConfidentiality] = useState(true);
  const [integrity, setIntegrity] = useState(false);
  const [availability, setAvailability] = useState(false);
  const [encryptionIntact, setEncryptionIntact] = useState(false);
  const [backupVerified, setBackupVerified] = useState(true);

  const [submitting, setSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    if (!open) {
      return;
    }
    setErrorMessage(null);
    if (editingTicket) {
      setIncidentId(editingTicket.incident_id);
      setTitle(editingTicket.title);
      setSourceSystem(editingTicket.source_system);
      setContainmentStatus(editingTicket.containment_status);
      setDetectedAt(toDatetimeLocal(editingTicket.detected_at_utc));
      setRgpdAwarenessAt(toDatetimeLocal(editingTicket.controller_awareness_at_utc));
      setNis2AwarenessAt(toDatetimeLocal(editingTicket.nis2_significant_awareness_at_utc));
      setEstimatedSubjects(editingTicket.estimated_affected_subjects);
      setCategories(editingTicket.affected_data_categories.join(", "));
      setLinkedRatIds(editingTicket.linked_rat_ids);
      setTechnicalSummary(editingTicket.technical_summary);
      setEntityInNis2(editingTicket.entity_in_nis2_scope);
      setSignificantDisruption(editingTicket.is_significant_service_disruption);
      setAffectsPersonalData(editingTicket.affects_personal_data);
      setHasArt9(editingTicket.has_special_categories_art9);
      setInvolvesMinors(editingTicket.involves_minors);
      setInvolvesFinancial(editingTicket.involves_financial_data);
      setMaliciousIntent(editingTicket.malicious_intent);
      setConfidentiality(editingTicket.cia_impact.confidentiality);
      setIntegrity(editingTicket.cia_impact.integrity);
      setAvailability(editingTicket.cia_impact.availability);
      setEncryptionIntact(editingTicket.cia_impact.encryption_at_rest_intact);
      setBackupVerified(editingTicket.cia_impact.backup_recovery_verified);
    } else {
      setIncidentId("");
      setTitle("");
      setSourceSystem("SIEM / SOC");
      setContainmentStatus("investigating");
      setDetectedAt(toDatetimeLocal(new Date().toISOString()));
      setRgpdAwarenessAt("");
      setNis2AwarenessAt("");
      setEstimatedSubjects(0);
      setCategories("Identificativos");
      setLinkedRatIds([]);
      setTechnicalSummary("");
      setEntityInNis2(true);
      setSignificantDisruption(false);
      setAffectsPersonalData(true);
      setHasArt9(false);
      setInvolvesMinors(false);
      setInvolvesFinancial(false);
      setMaliciousIntent(false);
      setConfidentiality(true);
      setIntegrity(false);
      setAvailability(false);
      setEncryptionIntact(false);
      setBackupVerified(true);
    }
  }, [open, editingTicket]);

  useEffect(() => {
    if (!open) {
      return;
    }
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) {
    return null;
  }

  const toggleRat = (ratId: string) => {
    setLinkedRatIds((prev) =>
      prev.includes(ratId) ? prev.filter((id) => id !== ratId) : [...prev, ratId],
    );
  };

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setSubmitting(true);
    setErrorMessage(null);

    const detectedIso = fromDatetimeLocal(detectedAt);
    if (!detectedIso) {
      setErrorMessage("La fecha de detección técnica es obligatoria.");
      setSubmitting(false);
      return;
    }

    const payload: SecurityIncidentTicket = {
      incident_id: incidentId.trim(),
      title: title.trim(),
      source_system: sourceSystem.trim(),
      detected_at_utc: detectedIso,
      controller_awareness_at_utc: fromDatetimeLocal(rgpdAwarenessAt),
      nis2_significant_awareness_at_utc: fromDatetimeLocal(nis2AwarenessAt),
      entity_in_nis2_scope: entityInNis2,
      is_significant_service_disruption: significantDisruption,
      affects_personal_data: affectsPersonalData,
      linked_rat_ids: linkedRatIds,
      affected_data_categories: categories
        .split(",")
        .map((c) => c.trim())
        .filter(Boolean),
      has_special_categories_art9: hasArt9,
      involves_minors: involvesMinors,
      involves_financial_data: involvesFinancial,
      estimated_affected_subjects: Number(estimatedSubjects),
      cia_impact: {
        confidentiality,
        integrity,
        availability,
        encryption_at_rest_intact: encryptionIntact,
        backup_recovery_verified: backupVerified,
      },
      malicious_intent: maliciousIntent,
      containment_status: containmentStatus,
      technical_summary: technicalSummary.trim(),
      rules_version: editingTicket?.rules_version ?? "1.0.0",
    };

    try {
      await onSave(payload);
      onClose();
    } catch (err) {
      if (err instanceof ApiError) {
        setErrorMessage(err.message);
      } else {
        setErrorMessage("No se pudo guardar el ticket de incidente.");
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
      aria-label={isEditing ? "Editar ticket SOC" : "Nuevo ticket SOC"}
      onClick={onClose}
    >
      <div
        className="flex max-h-[90vh] w-full max-w-3xl flex-col rounded border border-[var(--border)] bg-[var(--surface)]"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-[var(--border)] px-5 py-3.5">
          <h2 className="font-heading text-lg font-bold text-[var(--text-primary)]">
            {isEditing ? `Editar ${editingTicket.incident_id}` : "Nuevo ticket SOC ↔ DPO"}
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar formulario de incidente"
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
                value={incidentId}
                onChange={(e) => setIncidentId(e.target.value)}
                placeholder="INC-004"
                className={`${inputClass} font-mono disabled:opacity-60`}
              />
            </label>
            <label className="block sm:col-span-2">
              <span className="text-[11px] text-[var(--text-secondary)]">Título técnico</span>
              <input type="text" required value={title} onChange={(e) => setTitle(e.target.value)} className={inputClass} />
            </label>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <label className="block">
              <span className="text-[11px] text-[var(--text-secondary)]">Sistema origen</span>
              <input type="text" required value={sourceSystem} onChange={(e) => setSourceSystem(e.target.value)} className={inputClass} />
            </label>
            <label className="block">
              <span className="text-[11px] text-[var(--text-secondary)]">Estado contención</span>
              <select
                value={containmentStatus}
                onChange={(e) => setContainmentStatus(e.target.value as ContainmentStatus)}
                className={inputClass}
              >
                <option value="investigating">investigating</option>
                <option value="contained">contained</option>
                <option value="eradicated">eradicated</option>
                <option value="closed">closed</option>
              </select>
            </label>
            <label className="block">
              <span className="text-[11px] text-[var(--text-secondary)]">Afectados estimados</span>
              <input
                type="number"
                min={0}
                value={estimatedSubjects}
                onChange={(e) => setEstimatedSubjects(Number(e.target.value))}
                className={`${inputClass} tabular-nums`}
              />
            </label>
          </div>

          <div className="grid grid-cols-1 gap-3 rounded border border-[var(--border)] bg-[var(--bg)] p-3 sm:grid-cols-3">
            <label className="block">
              <span className="text-[11px] text-[var(--text-secondary)]">Detección técnica</span>
              <input type="datetime-local" required value={detectedAt} onChange={(e) => setDetectedAt(e.target.value)} className={`${inputClass} tabular-nums`} />
            </label>
            <label className="block">
              <span className="text-[11px] text-[var(--text-secondary)]">Constancia RGPD (opcional)</span>
              <input type="datetime-local" value={rgpdAwarenessAt} onChange={(e) => setRgpdAwarenessAt(e.target.value)} className={`${inputClass} tabular-nums`} />
            </label>
            <label className="block">
              <span className="text-[11px] text-[var(--text-secondary)]">Constancia NIS2 (opcional)</span>
              <input type="datetime-local" value={nis2AwarenessAt} onChange={(e) => setNis2AwarenessAt(e.target.value)} className={`${inputClass} tabular-nums`} />
            </label>
            <p className="text-[11px] text-[var(--text-secondary)] sm:col-span-3">
              Dejar vacío si no hay constancia formal aún: el reloj permanecerá en{" "}
              <code className="font-mono">pending_awareness</code> sin inventar plazo desde la detección.
            </p>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <fieldset className="space-y-2 rounded border border-[var(--border)] bg-[var(--bg)] p-3">
              <legend className="px-1 text-[11px] font-medium text-[var(--text-secondary)] uppercase">
                Alcance y riesgo
              </legend>
              <label className="flex cursor-pointer items-center gap-2">
                <input type="checkbox" checked={entityInNis2} onChange={(e) => setEntityInNis2(e.target.checked)} />
                <span>Entidad en ámbito NIS2</span>
              </label>
              <label className="flex cursor-pointer items-center gap-2">
                <input type="checkbox" checked={significantDisruption} onChange={(e) => setSignificantDisruption(e.target.checked)} />
                <span>Interrupción significativa de servicio</span>
              </label>
              <label className="flex cursor-pointer items-center gap-2">
                <input type="checkbox" checked={affectsPersonalData} onChange={(e) => setAffectsPersonalData(e.target.checked)} />
                <span>Afecta a datos personales</span>
              </label>
              <label className="flex cursor-pointer items-center gap-2">
                <input type="checkbox" checked={hasArt9} onChange={(e) => setHasArt9(e.target.checked)} />
                <span>Categorías especiales (Art. 9)</span>
              </label>
              <label className="flex cursor-pointer items-center gap-2">
                <input type="checkbox" checked={involvesMinors} onChange={(e) => setInvolvesMinors(e.target.checked)} />
                <span>Involucra menores</span>
              </label>
              <label className="flex cursor-pointer items-center gap-2">
                <input type="checkbox" checked={involvesFinancial} onChange={(e) => setInvolvesFinancial(e.target.checked)} />
                <span>Datos financieros</span>
              </label>
              <label className="flex cursor-pointer items-center gap-2">
                <input type="checkbox" checked={maliciousIntent} onChange={(e) => setMaliciousIntent(e.target.checked)} />
                <span>Intencionalidad maliciosa</span>
              </label>
            </fieldset>

            <fieldset className="space-y-2 rounded border border-[var(--border)] bg-[var(--bg)] p-3">
              <legend className="px-1 text-[11px] font-medium text-[var(--text-secondary)] uppercase">
                Tríada CIA y mitigación técnica
              </legend>
              <label className="flex cursor-pointer items-center gap-2">
                <input type="checkbox" checked={confidentiality} onChange={(e) => setConfidentiality(e.target.checked)} />
                <span>Confidencialidad comprometida</span>
              </label>
              <label className="flex cursor-pointer items-center gap-2">
                <input type="checkbox" checked={integrity} onChange={(e) => setIntegrity(e.target.checked)} />
                <span>Integridad alterada</span>
              </label>
              <label className="flex cursor-pointer items-center gap-2">
                <input type="checkbox" checked={availability} onChange={(e) => setAvailability(e.target.checked)} />
                <span>Disponibilidad afectada</span>
              </label>
              <label className="flex cursor-pointer items-center gap-2">
                <input type="checkbox" checked={encryptionIntact} onChange={(e) => setEncryptionIntact(e.target.checked)} />
                <span>Cifrado en reposo íntegro (clave segura)</span>
              </label>
              <label className="flex cursor-pointer items-center gap-2">
                <input type="checkbox" checked={backupVerified} onChange={(e) => setBackupVerified(e.target.checked)} />
                <span>Recuperación de copias verificada</span>
              </label>
            </fieldset>
          </div>

          <fieldset>
            <legend className="text-[11px] font-medium text-[var(--text-secondary)] uppercase">
              Tratamientos RAT vinculados
            </legend>
            <div className="mt-1.5 flex flex-wrap gap-2">
              {ratEntries.map((entry) => (
                <label
                  key={entry.activity.id}
                  className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1 text-[11px]"
                >
                  <input
                    type="checkbox"
                    checked={linkedRatIds.includes(entry.activity.id)}
                    onChange={() => toggleRat(entry.activity.id)}
                  />
                  <span className="font-mono">{entry.activity.id}</span>
                  <span className="text-[var(--text-secondary)]">{entry.activity.name}</span>
                </label>
              ))}
            </div>
          </fieldset>

          <label className="block">
            <span className="text-[11px] text-[var(--text-secondary)]">Categorías de datos afectadas (coma)</span>
            <input type="text" value={categories} onChange={(e) => setCategories(e.target.value)} className={inputClass} />
          </label>

          <label className="block">
            <span className="text-[11px] text-[var(--text-secondary)]">Resumen técnico (sin PII individual)</span>
            <textarea rows={2} value={technicalSummary} onChange={(e) => setTechnicalSummary(e.target.value)} className={inputClass} />
          </label>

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
              {submitting ? "Guardando..." : isEditing ? "Guardar cambios" : "Registrar ticket"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
