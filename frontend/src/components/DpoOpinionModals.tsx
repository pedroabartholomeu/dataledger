import { useState, type FormEvent } from "react";
import { X } from "@phosphor-icons/react";

import { createDpoOpinion, updateDpoOpinionDecision } from "../api/opinionsClient";
import type {
  DPOOpinion,
  ManagementDecisionStatus,
  OpinionRiskLevel,
} from "../types/opinions";

interface CreateOpinionModalProps {
  open: boolean;
  onClose: () => void;
  onCreated: (opinion: DPOOpinion) => Promise<void>;
}

export function CreateOpinionModal({ open, onClose, onCreated }: CreateOpinionModalProps) {
  const [opinionDate, setOpinionDate] = useState(new Date().toISOString().slice(0, 10));
  const [department, setDepartment] = useState("");
  const [subject, setSubject] = useState("");
  const [riskLevel, setRiskLevel] = useState<OpinionRiskLevel>("high");
  const [legalRef, setLegalRef] = useState("Art. 39.1.a RGPD");
  const [linkedRats, setLinkedRats] = useState("");
  const [linkedVendors, setLinkedVendors] = useState("");
  const [recommendation, setRecommendation] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const created = await createDpoOpinion({
        opinion_date: opinionDate,
        requesting_department: department.trim(),
        subject: subject.trim(),
        risk_level: riskLevel,
        legal_reference: legalRef.trim() || "Art. 39.1.a RGPD",
        linked_rat_ids: linkedRats.split(",").map((s) => s.trim()).filter(Boolean),
        linked_vendor_ids: linkedVendors.split(",").map((s) => s.trim()).filter(Boolean),
        dpo_recommendation: recommendation.trim(),
      });
      setDepartment("");
      setSubject("");
      setLinkedRats("");
      setLinkedVendors("");
      setRecommendation("");
      await onCreated(created);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo registrar el dictamen.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 p-4">
      <form
        onSubmit={(e) => void handleSubmit(e)}
        className="w-full max-w-lg space-y-3 rounded-lg border border-[var(--border)] bg-[var(--surface)] p-5 text-xs shadow-xl"
      >
        <div className="flex items-center justify-between border-b border-[var(--border)] pb-2">
          <h3 className="font-heading text-sm font-bold text-[var(--text-primary)]">
            Nuevo Dictamen DPO (Art. 39.1.a RGPD)
          </h3>
          <button type="button" onClick={onClose} className="cursor-pointer p-1">
            <X size={15} aria-hidden="true" />
          </button>
        </div>
        {error && <p className="text-xs text-[var(--critical)]">{error}</p>}
        <div className="grid grid-cols-2 gap-2">
          <label className="block">
            <span className="text-[11px] font-medium text-[var(--text-secondary)]">Fecha</span>
            <input
              type="date"
              required
              value={opinionDate}
              onChange={(e) => setOpinionDate(e.target.value)}
              className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-[var(--text-primary)]"
            />
          </label>
          <label className="block">
            <span className="text-[11px] font-medium text-[var(--text-secondary)]">Nivel de riesgo</span>
            <select
              value={riskLevel}
              onChange={(e) => setRiskLevel(e.target.value as OpinionRiskLevel)}
              className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-[var(--text-primary)]"
            >
              <option value="low">Bajo</option>
              <option value="medium">Medio</option>
              <option value="high">Alto</option>
              <option value="critical">Crítico</option>
            </select>
          </label>
        </div>
        <label className="block">
          <span className="text-[11px] font-medium text-[var(--text-secondary)]">Departamento solicitante</span>
          <input
            type="text"
            required
            value={department}
            onChange={(e) => setDepartment(e.target.value)}
            placeholder="Ej. Marketing, RRHH, IT / Sistemas"
            className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-[var(--text-primary)]"
          />
        </label>
        <label className="block">
          <span className="text-[11px] font-medium text-[var(--text-secondary)]">Asunto / Proyecto</span>
          <input
            type="text"
            required
            value={subject}
            onChange={(e) => setSubject(e.target.value)}
            className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-[var(--text-primary)]"
          />
        </label>
        <div className="grid grid-cols-3 gap-2">
          <label className="block">
            <span className="text-[11px] font-medium text-[var(--text-secondary)]">Artículo legal</span>
            <input
              type="text"
              value={legalRef}
              onChange={(e) => setLegalRef(e.target.value)}
              className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-[var(--text-primary)]"
            />
          </label>
          <label className="block">
            <span className="text-[11px] font-medium text-[var(--text-secondary)]">RAT (coma)</span>
            <input
              type="text"
              value={linkedRats}
              onChange={(e) => setLinkedRats(e.target.value)}
              placeholder="RAT-001"
              className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 font-mono text-[var(--text-primary)]"
            />
          </label>
          <label className="block">
            <span className="text-[11px] font-medium text-[var(--text-secondary)]">Proveedores</span>
            <input
              type="text"
              value={linkedVendors}
              onChange={(e) => setLinkedVendors(e.target.value)}
              placeholder="VND-003"
              className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 font-mono text-[var(--text-primary)]"
            />
          </label>
        </div>
        <label className="block">
          <span className="text-[11px] font-medium text-[var(--text-secondary)]">Recomendación formal del DPO</span>
          <textarea
            required
            rows={4}
            value={recommendation}
            onChange={(e) => setRecommendation(e.target.value)}
            className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-[var(--text-primary)]"
          />
        </label>
        <div className="flex justify-end gap-2 pt-1">
          <button type="button" onClick={onClose} className="cursor-pointer rounded border border-[var(--border)] px-3 py-1.5">
            Cancelar
          </button>
          <button
            type="submit"
            disabled={saving}
            className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 font-medium text-[var(--surface)] disabled:opacity-50"
          >
            {saving ? "Guardando..." : "Emitir dictamen"}
          </button>
        </div>
      </form>
    </div>
  );
}

interface DecisionOpinionModalProps {
  opinion: DPOOpinion | null;
  onClose: () => void;
  onUpdated: (opinion: DPOOpinion) => Promise<void>;
}

export function DecisionOpinionModal({ opinion, onClose, onUpdated }: DecisionOpinionModalProps) {
  const [decisionStatus, setDecisionStatus] = useState<ManagementDecisionStatus>(
    opinion?.management_decision ?? "accepted",
  );
  const [decisionDate, setDecisionDate] = useState(
    opinion?.management_decision_date ?? new Date().toISOString().slice(0, 10),
  );
  const [decisionRationale, setDecisionRationale] = useState(opinion?.management_rationale ?? "");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!opinion) return null;

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const updated = await updateDpoOpinionDecision(opinion.opinion_id, {
        management_decision: decisionStatus,
        management_decision_date: decisionDate || null,
        management_rationale: decisionRationale.trim(),
      });
      await onUpdated(updated);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al guardar decisión de Dirección.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 p-4">
      <form
        onSubmit={(e) => void handleSubmit(e)}
        className="w-full max-w-md space-y-3 rounded-lg border border-[var(--border)] bg-[var(--surface)] p-5 text-xs shadow-xl"
      >
        <div className="flex items-center justify-between border-b border-[var(--border)] pb-2">
          <h3 className="font-heading text-sm font-bold text-[var(--text-primary)]">
            Decisión de Dirección — {opinion.opinion_id}
          </h3>
          <button type="button" onClick={onClose} className="cursor-pointer p-1">
            <X size={15} aria-hidden="true" />
          </button>
        </div>
        {error && <p className="text-xs text-[var(--critical)]">{error}</p>}
        <label className="block">
          <span className="text-[11px] font-medium text-[var(--text-secondary)]">Estado de decisión</span>
          <select
            value={decisionStatus}
            onChange={(e) => setDecisionStatus(e.target.value as ManagementDecisionStatus)}
            className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-[var(--text-primary)]"
          >
            <option value="pending">Pendiente</option>
            <option value="accepted">Aceptada</option>
            <option value="partially_accepted">Aceptada parcialmente</option>
            <option value="rejected_risk_assumed">Rechazada / Riesgo asumido por Dirección</option>
          </select>
        </label>
        <label className="block">
          <span className="text-[11px] font-medium text-[var(--text-secondary)]">Fecha de resolución</span>
          <input
            type="date"
            value={decisionDate}
            onChange={(e) => setDecisionDate(e.target.value)}
            className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-[var(--text-primary)]"
          />
        </label>
        <label className="block">
          <span className="text-[11px] font-medium text-[var(--text-secondary)]">Justificación de Dirección</span>
          <textarea
            rows={3}
            value={decisionRationale}
            onChange={(e) => setDecisionRationale(e.target.value)}
            placeholder="Motivo documentado de aceptación o asunción de riesgo..."
            className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-[var(--text-primary)]"
          />
        </label>
        <div className="flex justify-end gap-2">
          <button type="button" onClick={onClose} className="cursor-pointer rounded border border-[var(--border)] px-3 py-1.5">
            Cancelar
          </button>
          <button
            type="submit"
            disabled={saving}
            className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 font-medium text-[var(--surface)] disabled:opacity-50"
          >
            {saving ? "Guardando..." : "Guardar resolución"}
          </button>
        </div>
      </form>
    </div>
  );
}
