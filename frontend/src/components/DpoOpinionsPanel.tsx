import { useState } from "react";
import {
  DownloadSimple,
  FilePdf,
  Gavel,
  Paperclip,
  Plus,
  SealCheck,
  Warning,
  X,
} from "@phosphor-icons/react";

import { downloadOpinionPdf, downloadOpinionsCsv } from "../api/opinionsClient";
import type {
  DPOOpinion,
  ManagementDecisionStatus,
  OpinionRiskLevel,
} from "../types/opinions";
import { CreateOpinionModal, DecisionOpinionModal } from "./DpoOpinionModals";
import { EmptyState } from "./EmptyState";
import { EvidenceVaultSection } from "./EvidenceVaultSection";
import { LegalArticleTag } from "./LegalArticleTag";
import { StatusBadge } from "./StatusBadge";

interface DpoOpinionsPanelProps {
  opinions: DPOOpinion[];
  loading: boolean;
  onRefresh: () => Promise<void>;
  onNotify?: (message: string) => void;
  createOpen?: boolean;
  onCloseCreate?: () => void;
  onOpenCreate?: () => void;
}

const RISK_META: Record<
  OpinionRiskLevel,
  { label: string; tone: "neutral" | "warning" | "critical" | "ok" }
> = {
  low: { label: "Bajo", tone: "ok" },
  medium: { label: "Medio", tone: "neutral" },
  high: { label: "Alto", tone: "warning" },
  critical: { label: "Crítico", tone: "critical" },
};

const DECISION_LABELS: Record<ManagementDecisionStatus, string> = {
  pending: "Pendiente",
  accepted: "Aceptada",
  partially_accepted: "Aceptada parcialmente",
  rejected_risk_assumed: "Rechazada / Riesgo asumido",
};

export function DpoOpinionsPanel({
  opinions,
  loading,
  onRefresh,
  onNotify,
  createOpen = false,
  onCloseCreate,
  onOpenCreate,
}: DpoOpinionsPanelProps) {
  const [localCreateOpen, setLocalCreateOpen] = useState(false);
  const [selectedOpinion, setSelectedOpinion] = useState<DPOOpinion | null>(null);
  const [decisionTarget, setDecisionTarget] = useState<DPOOpinion | null>(null);

  const showCreateModal = createOpen || localCreateOpen;
  const closeCreateModal = () => {
    setLocalCreateOpen(false);
    onCloseCreate?.();
  };

  const assumedCount = opinions.filter((o) => o.is_high_risk_assumed).length;

  return (
    <div className="space-y-4">
      <section className="rounded border border-[var(--border)] bg-[var(--surface)] p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <SealCheck size={18} className="text-[var(--text-primary)]" aria-hidden="true" />
            <div>
              <h2 className="font-heading text-sm font-bold text-[var(--text-primary)]">
                Registro de Asesoramiento y Dictámenes del DPO
              </h2>
              <p className="text-xs text-[var(--text-secondary)]">
                Salvaguarda de independencia y separación de responsabilidad ante Dirección ·{" "}
                <LegalArticleTag label="Art. 39.1.a RGPD" /> ·{" "}
                <LegalArticleTag label="Art. 38.3 RGPD" />
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => void downloadOpinionsCsv()}
              className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--surface)]"
            >
              <DownloadSimple size={14} aria-hidden="true" />
              CSV
            </button>
            <button
              type="button"
              onClick={() => (onOpenCreate ? onOpenCreate() : setLocalCreateOpen(true))}
              className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)] hover:opacity-90"
            >
              <Plus size={14} weight="bold" aria-hidden="true" />
              Nuevo dictamen
            </button>
          </div>
        </div>

        {assumedCount > 0 && (
          <div className="mt-3 flex items-center gap-2 rounded border border-amber-500/45 bg-amber-500/12 px-3 py-2 text-xs text-amber-900 dark:border-amber-400/45 dark:text-amber-200">
            <Warning size={15} className="shrink-0" aria-hidden="true" />
            <span>
              <strong>{assumedCount}</strong> dictamen(es) de riesgo Alto o Crítico han sido rechazados y asumidos formalmente por Dirección. Constan en el Pulso Ejecutivo y la Memoria Anual.
            </span>
          </div>
        )}
      </section>

      <section className="rounded border border-[var(--border)] bg-[var(--surface)]">
        {loading ? (
          <p className="p-6 text-center text-xs text-[var(--text-secondary)]">
            Cargando dictámenes...
          </p>
        ) : opinions.length === 0 ? (
          <div className="p-6">
            <EmptyState
              title="Sin dictámenes DPO registrados"
              description="Documenta el asesoramiento formal del DPO y la decisión de Dirección para acreditar responsabilidad proactiva."
            />
          </div>
        ) : (
          <div className="max-h-[58vh] overflow-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead className="sticky top-0 z-10 border-b border-[var(--border)] bg-[var(--surface)] text-[10px] font-semibold uppercase tracking-wider text-[var(--text-secondary)]">
                <tr>
                  <th className="px-3 py-2.5">ID</th>
                  <th className="px-3 py-2.5">Fecha</th>
                  <th className="px-3 py-2.5">Departamento / Asunto</th>
                  <th className="px-3 py-2.5">Normativa</th>
                  <th className="px-3 py-2.5">Riesgo</th>
                  <th className="px-3 py-2.5">Decisión Dirección</th>
                  <th className="px-3 py-2.5 text-right">Acciones</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]">
                {opinions.map((op) => {
                  const risk = RISK_META[op.risk_level];
                  return (
                    <tr
                      key={op.opinion_id}
                      className={
                        op.is_high_risk_assumed
                          ? "bg-red-500/8 hover:bg-red-500/12 dark:bg-red-500/12"
                          : "hover:bg-[var(--bg)]/70"
                      }
                    >
                      <td className="whitespace-nowrap px-3 py-2.5 font-mono font-semibold text-[var(--text-primary)]">
                        {op.opinion_id}
                      </td>
                      <td className="whitespace-nowrap px-3 py-2.5 font-mono tabular-nums text-[var(--text-secondary)]">
                        {op.opinion_date}
                      </td>
                      <td className="px-3 py-2.5">
                        <p className="font-medium text-[var(--text-primary)]">{op.subject}</p>
                        <p className="text-[11px] text-[var(--text-secondary)]">
                          {op.requesting_department}
                          {op.linked_rat_ids.length > 0 && ` · RAT: ${op.linked_rat_ids.join(", ")}`}
                          {op.linked_vendor_ids.length > 0 && ` · Prov: ${op.linked_vendor_ids.join(", ")}`}
                        </p>
                      </td>
                      <td className="whitespace-nowrap px-3 py-2.5">
                        <LegalArticleTag label={op.legal_reference} />
                      </td>
                      <td className="whitespace-nowrap px-3 py-2.5">
                        <StatusBadge tone={risk.tone}>{risk.label}</StatusBadge>
                      </td>
                      <td className="whitespace-nowrap px-3 py-2.5">
                        {op.is_high_risk_assumed ? (
                          <StatusBadge tone="critical">Riesgo asumido (Dirección)</StatusBadge>
                        ) : (
                          <StatusBadge
                            tone={
                              op.management_decision === "accepted"
                                ? "ok"
                                : op.management_decision === "pending"
                                  ? "neutral"
                                  : "warning"
                            }
                          >
                            {DECISION_LABELS[op.management_decision]}
                          </StatusBadge>
                        )}
                      </td>
                      <td className="whitespace-nowrap px-3 py-2.5 text-right">
                        <div className="inline-flex items-center gap-1">
                          <button
                            type="button"
                            title="Ver recomendación y evidencias"
                            onClick={() => setSelectedOpinion(op)}
                            className="cursor-pointer rounded border border-[var(--border)] px-2 py-1 text-[11px] font-medium text-[var(--text-primary)] hover:bg-[var(--bg)]"
                          >
                            <Paperclip size={12} className="mr-1 inline" aria-hidden="true" />
                            Detalle
                          </button>
                          <button
                            type="button"
                            title="Registrar decisión de Dirección"
                            onClick={() => setDecisionTarget(op)}
                            className="cursor-pointer rounded border border-[var(--border)] px-2 py-1 text-[11px] font-medium text-[var(--text-primary)] hover:bg-[var(--bg)]"
                          >
                            <Gavel size={12} className="mr-1 inline" aria-hidden="true" />
                            Decisión
                          </button>
                          <button
                            type="button"
                            title="Descargar Dictamen A4 firmado PDF"
                            onClick={() => void downloadOpinionPdf(op.opinion_id)}
                            className="cursor-pointer rounded border border-[var(--border)] p-1 text-[var(--text-secondary)] hover:bg-[var(--bg)] hover:text-[var(--text-primary)]"
                          >
                            <FilePdf size={14} aria-hidden="true" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {selectedOpinion && (
        <section className="space-y-3 rounded border border-[var(--border)] bg-[var(--surface)] p-4">
          <div className="flex items-start justify-between gap-2 border-b border-[var(--border)] pb-2">
            <div>
              <h3 className="font-heading text-sm font-bold text-[var(--text-primary)]">
                {selectedOpinion.opinion_id} — {selectedOpinion.subject}
              </h3>
              <p className="text-xs text-[var(--text-secondary)]">
                {selectedOpinion.requesting_department} · {selectedOpinion.opinion_date} ·{" "}
                <LegalArticleTag label={selectedOpinion.legal_reference} />
              </p>
            </div>
            <button
              type="button"
              onClick={() => setSelectedOpinion(null)}
              className="cursor-pointer rounded p-1 text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            >
              <X size={15} aria-hidden="true" />
            </button>
          </div>
          <div className="grid grid-cols-1 gap-3 text-xs md:grid-cols-2">
            <div className="rounded border border-[var(--border)] bg-[var(--bg)] p-3">
              <p className="text-[10px] font-semibold uppercase text-[var(--text-secondary)]">
                Recomendación formal del DPO
              </p>
              <p className="mt-1 whitespace-pre-wrap text-[var(--text-primary)]">
                {selectedOpinion.dpo_recommendation}
              </p>
            </div>
            <div className="rounded border border-[var(--border)] bg-[var(--bg)] p-3">
              <p className="text-[10px] font-semibold uppercase text-[var(--text-secondary)]">
                Resolución de Dirección ({DECISION_LABELS[selectedOpinion.management_decision]})
              </p>
              <p className="mt-1 text-[var(--text-primary)]">
                {selectedOpinion.management_rationale || "Sin justificación registrada todavía."}
              </p>
            </div>
          </div>
          <EvidenceVaultSection
            entityType="dpo_opinions"
            entityId={selectedOpinion.opinion_id}
            onNotify={onNotify}
          />
        </section>
      )}

      <CreateOpinionModal
        open={showCreateModal}
        onClose={closeCreateModal}
        onCreated={async (created) => {
          await onRefresh();
          onNotify?.(`Dictamen ${created.opinion_id} emitido y sellado en Libro Mayor SHA-256.`);
        }}
      />

      <DecisionOpinionModal
        key={decisionTarget?.opinion_id ?? "none"}
        opinion={decisionTarget}
        onClose={() => setDecisionTarget(null)}
        onUpdated={async (updated) => {
          if (selectedOpinion?.opinion_id === updated.opinion_id) {
            setSelectedOpinion(updated);
          }
          await onRefresh();
          onNotify?.(`Resolución de Dirección registrada para ${updated.opinion_id}.`);
        }}
      />
    </div>
  );
}
