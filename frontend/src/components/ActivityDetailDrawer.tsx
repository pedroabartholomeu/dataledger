import { useEffect, useState, type FormEvent } from "react";
import { CheckCircle, WarningCircle, X } from "@phosphor-icons/react";

import { addActivityReview, ApiError, getActivityAudit } from "../api/ratClient";
import type {
  ActivityAuditDetail,
  DPOReviewRecord,
  ReviewDecision,
  TechnicalControl,
} from "../types/rat";
import type { CapaFormPrefill } from "./CapaFormModal";
import { AiActAssessmentSection } from "./AiActAssessmentSection";
import { DpiaFullSection } from "./DpiaFullSection";
import { DpiaScreeningSection } from "./DpiaScreeningSection";
import { EvidenceVaultSection } from "./EvidenceVaultSection";
import { LayeredNoticeSection } from "./LayeredNoticeSection";
import { LiaAssessmentSection } from "./LiaAssessmentSection";
import { StatusBadge, type BadgeTone } from "./StatusBadge";
import { TomsControlsSection } from "./TomsControlsSection";

interface ActivityDetailDrawerProps {
  activityId: string | null;
  controlsCatalog: Record<string, TechnicalControl>;
  rulesVersion: string;
  onClose: () => void;
  onReviewAdded: () => Promise<void>;
  onCreateCapa?: (prefill: CapaFormPrefill) => void;
}

const SEVERITY_META: Record<string, { label: string; tone: BadgeTone }> = {
  critical: { label: "Crítica", tone: "critical" },
  high: { label: "Alta", tone: "warning" },
  medium: { label: "Media", tone: "accent" },
};

const DECISION_LABELS: Record<ReviewDecision, { label: string; tone: BadgeTone }> = {
  approved: { label: "Aprobado", tone: "ok" },
  risk_accepted: { label: "Riesgo aceptado", tone: "warning" },
  remediation_required: { label: "Requiere remediación", tone: "critical" },
};

export function ActivityDetailDrawer({
  activityId,
  controlsCatalog,
  rulesVersion,
  onClose,
  onReviewAdded,
  onCreateCapa,
}: ActivityDetailDrawerProps) {
  const [detail, setDetail] = useState<ActivityAuditDetail | null>(null);
  const [drawerTab, setDrawerTab] = useState<
    "audit" | "dpia" | "dpia_full" | "lia" | "toms" | "ai_act" | "art11"
  >("audit");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [reviewer, setReviewer] = useState("DPO Interno");
  const [decision, setDecision] = useState<ReviewDecision>("remediation_required");
  const [rationale, setRationale] = useState("");
  const [savingReview, setSavingReview] = useState(false);
  const [reviewError, setReviewError] = useState<string | null>(null);

  useEffect(() => {
    if (!activityId) {
      setDetail(null);
      return;
    }

    let cancelled = false;
    setLoading(true);
    setError(null);
    setReviewError(null);
    setRationale("");

    getActivityAudit(activityId)
      .then((res) => {
        if (!cancelled) {
          setDetail(res.data);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "No se pudo cargar la auditoría.");
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [activityId]);

  useEffect(() => {
    if (!activityId) {
      return;
    }
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [activityId, onClose]);

  if (!activityId) {
    return null;
  }

  const handleSubmitReview = async (event: FormEvent) => {
    event.preventDefault();
    if (!detail) {
      return;
    }
    setSavingReview(true);
    setReviewError(null);

    const record: DPOReviewRecord = {
      review_id: `REV-${detail.activity.id}-${Date.now()}`,
      activity_id: detail.activity.id,
      reviewer: reviewer.trim(),
      rules_version: rulesVersion,
      decision,
      rationale: rationale.trim(),
      covered_signal_ids: [...new Set(detail.findings.map((f) => f.rule_triggered))],
    };

    try {
      await addActivityReview(detail.activity.id, record);
      const refreshed = await getActivityAudit(detail.activity.id);
      setDetail(refreshed.data);
      setRationale("");
      await onReviewAdded();
    } catch (err) {
      if (err instanceof ApiError) {
        setReviewError(err.message);
      } else {
        setReviewError("No se pudo registrar la revisión DPO.");
      }
    } finally {
      setSavingReview(false);
    }
  };

  const implemented = new Set(detail?.activity.implemented_controls ?? []);
  const catalogList = Object.values(controlsCatalog);

  return (
    <div
      className="fixed inset-0 z-40 flex justify-end bg-black/45"
      role="dialog"
      aria-modal="true"
      aria-label={`Auditoría de ${activityId}`}
      onClick={onClose}
    >
      <aside
        className="flex h-full w-full max-w-[780px] flex-col border-l border-[var(--border)] bg-[var(--surface)]"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-3 border-b border-[var(--border)] px-5 py-4">
          <div className="min-w-0">
            <p className="font-mono text-[11px] text-[var(--text-secondary)] tabular-nums">
              {activityId}
            </p>
            <h2 className="font-heading text-lg font-bold text-[var(--text-primary)]">
              {detail?.activity.name ?? "Cargando auditoría..."}
            </h2>
            <div className="mt-2 inline-flex flex-wrap gap-0.5 rounded border border-[var(--border)] bg-[var(--bg)] p-0.5">
              {(
                [
                  ["audit", "Art. 30"],
                  ["dpia", "Cribado"],
                  ["dpia_full", "EIPD"],
                  ["lia", "LIA 6.1.f"],
                  ["toms", "TOMs"],
                  ["ai_act", "AI Act"],
                  ["art11", "Capas Art. 11"],
                ] as const
              ).map(([tabId, label]) => (
                <button
                  key={tabId}
                  type="button"
                  onClick={() => setDrawerTab(tabId)}
                  className={`cursor-pointer rounded px-2 py-1 text-[11px] font-medium whitespace-nowrap ${
                    drawerTab === tabId
                      ? "bg-[var(--surface)] text-[var(--text-primary)]"
                      : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>
          <div className="flex shrink-0 items-center gap-2">
            {onCreateCapa && (
              <button
                type="button"
                onClick={() =>
                  onCreateCapa({
                    source_module: "rat",
                    source_entity_id: activityId,
                    title: `Plan de remediación para ${detail?.activity.name ?? activityId}`,
                    severity: "high",
                    owner_role: "DPO",
                  })
                }
                className="cursor-pointer rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1 text-xs font-medium whitespace-nowrap text-[var(--text-primary)] hover:bg-[var(--surface)]"
              >
                Crear CAPA
              </button>
            )}
            <button
              type="button"
              onClick={onClose}
              aria-label="Cerrar panel de auditoría"
              className="inline-flex h-8 w-8 shrink-0 cursor-pointer items-center justify-center rounded border border-[var(--border)] text-[var(--text-primary)] hover:bg-[var(--bg)]"
            >
              <X size={16} aria-hidden="true" />
            </button>
          </div>
        </div>

        <div className="flex-1 space-y-6 overflow-y-auto px-5 py-4 text-xs">
          {loading ? (
            <div className="space-y-3">
              {[1, 2, 3, 4].map((n) => (
                <div key={n} className="h-16 w-full animate-pulse rounded bg-[var(--border)]/60" />
              ))}
            </div>
          ) : error ? (
            <div className="rounded border border-[var(--critical)]/40 bg-[var(--critical)]/10 p-3 text-[var(--critical)]">
              {error}
            </div>
          ) : detail && drawerTab === "dpia" ? (
            <DpiaScreeningSection
              activity={detail.activity}
              screenings={detail.dpia_screenings ?? []}
              onUpdated={async () => {
                const refreshed = await getActivityAudit(detail.activity.id);
                setDetail(refreshed.data);
                await onReviewAdded();
              }}
            />
          ) : detail && drawerTab === "dpia_full" ? (
            <DpiaFullSection
              activityId={detail.activity.id}
              activityName={detail.activity.name}
              onUpdated={onReviewAdded}
              onCreateCapa={onCreateCapa}
            />
          ) : detail && drawerTab === "lia" ? (
            <LiaAssessmentSection
              activityId={detail.activity.id}
              activityName={detail.activity.name}
              usesLegitimateInterest={
                detail.activity.purpose_bases.some((pb) => pb.legal_basis_code === "art_6_1_f") ||
                detail.activity.legal_basis.toLowerCase().includes("6.1.f") ||
                detail.activity.legal_basis.toLowerCase().includes("interés legítimo")
              }
              onUpdated={onReviewAdded}
              onCreateCapa={onCreateCapa}
            />
          ) : detail && drawerTab === "toms" ? (
            <TomsControlsSection
              activityId={detail.activity.id}
              activityName={detail.activity.name}
              onUpdated={onReviewAdded}
              onCreateCapa={onCreateCapa}
            />
          ) : detail && drawerTab === "art11" ? (
            <LayeredNoticeSection activityId={detail.activity.id} />
          ) : detail && drawerTab === "ai_act" ? (
            <AiActAssessmentSection
              activity={detail.activity}
              assessments={detail.ai_act_assessments ?? []}
              onUpdated={async () => {
                const refreshed = await getActivityAudit(detail.activity.id);
                setDetail(refreshed.data);
                await onReviewAdded();
              }}
            />
          ) : detail ? (
            <>
              <section>
                <h3 className="font-heading text-sm font-semibold text-[var(--text-primary)]">
                  1. Ficha Art. 30 RGPD
                </h3>
                <dl className="mt-2 grid grid-cols-1 gap-2 rounded border border-[var(--border)] bg-[var(--bg)] p-3 sm:grid-cols-2">
                  <div>
                    <dt className="text-[11px] text-[var(--text-secondary)]">Responsable</dt>
                    <dd className="font-medium text-[var(--text-primary)]">{detail.activity.controller_name}</dd>
                  </div>
                  <div>
                    <dt className="text-[11px] text-[var(--text-secondary)]">Departamento</dt>
                    <dd className="font-medium text-[var(--text-primary)]">{detail.activity.department}</dd>
                  </div>
                  <div className="sm:col-span-2">
                    <dt className="text-[11px] text-[var(--text-secondary)]">Finalidad</dt>
                    <dd className="text-[var(--text-primary)]">{detail.activity.purpose}</dd>
                  </div>
                  <div>
                    <dt className="text-[11px] text-[var(--text-secondary)]">Base legitimadora</dt>
                    <dd className="text-[var(--text-primary)]">{detail.activity.legal_basis}</dd>
                  </div>
                  <div>
                    <dt className="text-[11px] text-[var(--text-secondary)]">Excepción Art. 9.2</dt>
                    <dd className="text-[var(--text-primary)]">
                      {detail.activity.special_category_basis || (detail.activity.has_special_categories ? "Sin definir" : "No aplica")}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-[11px] text-[var(--text-secondary)]">Colectivos</dt>
                    <dd className="text-[var(--text-primary)]">
                      {detail.activity.data_subjects.join(", ") || "—"}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-[11px] text-[var(--text-secondary)]">Categorías de datos</dt>
                    <dd className="text-[var(--text-primary)]">
                      {detail.activity.data_categories.join(", ") || "—"}
                    </dd>
                  </div>
                  <div className="sm:col-span-2">
                    <dt className="text-[11px] text-[var(--text-secondary)]">Conservación</dt>
                    <dd className="text-[var(--text-primary)]">{detail.activity.retention_period || "Sin definir"}</dd>
                  </div>
                  <div>
                    <dt className="text-[11px] text-[var(--text-secondary)]">Última revisión / Ciclo</dt>
                    <dd className="text-[var(--text-primary)] tabular-nums">
                      {detail.activity.last_reviewed_at} · cada {detail.activity.review_cycle_months} meses
                    </dd>
                  </div>
                  <div>
                    <dt className="text-[11px] text-[var(--text-secondary)]">Transferencias internacionales</dt>
                    <dd className="text-[var(--text-primary)]">
                      {detail.activity.international_transfers
                        ? `${detail.activity.transfer_destinations.join(", ")} (${detail.activity.transfer_mechanism})`
                        : "No"}
                    </dd>
                  </div>
                </dl>
              </section>

              <section>
                <h3 className="font-heading text-sm font-semibold text-[var(--text-primary)]">
                  2. Controles Art. 32 / ISO 27001 / ENS
                </h3>
                <div className="mt-2 divide-y divide-[var(--border)] rounded border border-[var(--border)]">
                  {catalogList.map((ctrl) => {
                    const ok = implemented.has(ctrl.id);
                    return (
                      <div key={ctrl.id} className="flex items-start justify-between gap-3 px-3 py-2.5">
                        <div className="flex items-start gap-2">
                          {ok ? (
                            <CheckCircle size={16} weight="fill" className="mt-0.5 shrink-0 text-[var(--ok)]" aria-hidden="true" />
                          ) : (
                            <WarningCircle size={16} weight="fill" className="mt-0.5 shrink-0 text-[var(--warning)]" aria-hidden="true" />
                          )}
                          <div>
                            <p className="font-medium text-[var(--text-primary)]">
                              <span className="font-mono text-[11px]">{ctrl.id}</span> · {ctrl.name}
                            </p>
                            <p className="text-[11px] text-[var(--text-secondary)]">
                              {ctrl.gdpr_ref} · ISO {ctrl.iso27001_ref} · ENS {ctrl.ens_ref}
                            </p>
                          </div>
                        </div>
                        <StatusBadge tone={ok ? "ok" : "warning"}>
                          {ok ? "Activo" : "Ausente"}
                        </StatusBadge>
                      </div>
                    );
                  })}
                </div>
              </section>

              <section>
                <div className="flex items-center justify-between gap-2">
                  <h3 className="font-heading text-sm font-semibold text-[var(--text-primary)]">
                    3. Señales del Motor Determinista ({detail.findings.length})
                  </h3>
                  <StatusBadge tone="neutral">Validación humana requerida</StatusBadge>
                </div>
                {detail.findings.length === 0 ? (
                  <p className="mt-2 rounded border border-[var(--ok)]/30 bg-[var(--ok)]/10 p-3 text-[var(--ok)]">
                    Sin brechas detectadas con las reglas v{rulesVersion}.
                  </p>
                ) : (
                  <div className="mt-2 space-y-2">
                    {detail.findings.map((finding, idx) => {
                      const sev = SEVERITY_META[finding.severity] ?? SEVERITY_META.medium;
                      return (
                        <div
                          key={`${finding.rule_triggered}-${finding.control_id ?? idx}`}
                          className="rounded border border-[var(--border)] bg-[var(--bg)] p-3"
                        >
                          <div className="flex flex-wrap items-center gap-2">
                            <StatusBadge tone={sev.tone}>{sev.label}</StatusBadge>
                            <span className="font-mono text-[11px] font-medium text-[var(--text-primary)]">
                              {finding.rule_triggered}
                            </span>
                            {finding.control_id && (
                              <span className="font-mono text-[11px] text-[var(--text-secondary)]">
                                {finding.control_id}
                              </span>
                            )}
                          </div>
                          <p className="mt-1.5 text-[var(--text-primary)]">{finding.explanation}</p>
                          <p className="mt-1 text-[11px] text-[var(--text-secondary)]">{finding.legal_ref}</p>
                        </div>
                      );
                    })}
                  </div>
                )}
              </section>

              <section>
                <h3 className="font-heading text-sm font-semibold text-[var(--text-primary)]">
                  4. Revisiones DPO (append-only · {detail.reviews.length})
                </h3>
                {detail.reviews.length > 0 && (
                  <div className="mt-2 space-y-2">
                    {detail.reviews.map((rev) => {
                      const meta = DECISION_LABELS[rev.decision];
                      return (
                        <div key={rev.review_id} className="rounded border border-[var(--border)] p-3">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <div className="flex items-center gap-2">
                              <StatusBadge tone={meta.tone}>{meta.label}</StatusBadge>
                              <span className="font-medium text-[var(--text-primary)]">{rev.reviewer}</span>
                            </div>
                            <span className="font-mono text-[11px] text-[var(--text-secondary)] tabular-nums">
                              {rev.reviewed_at_utc ? rev.reviewed_at_utc.slice(0, 19).replace("T", " ") : ""}
                            </span>
                          </div>
                          <p className="mt-1.5 text-[var(--text-primary)]">{rev.rationale}</p>
                        </div>
                      );
                    })}
                  </div>
                )}

                <form onSubmit={handleSubmitReview} className="mt-3 space-y-2.5 rounded border border-[var(--border)] bg-[var(--bg)] p-3">
                  <p className="text-[11px] font-medium text-[var(--text-secondary)] uppercase">
                    Registrar nueva revisión humana
                  </p>
                  {reviewError && (
                    <div className="rounded border border-[var(--critical)]/40 bg-[var(--critical)]/10 p-2 text-[var(--critical)]">
                      {reviewError}
                    </div>
                  )}
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    <input
                      type="text"
                      required
                      minLength={2}
                      value={reviewer}
                      onChange={(e) => setReviewer(e.target.value)}
                      placeholder="Responsable de revisión"
                      className="rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-xs text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none"
                    />
                    <select
                      value={decision}
                      onChange={(e) => setDecision(e.target.value as ReviewDecision)}
                      className="rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-xs text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none"
                    >
                      <option value="remediation_required">Requiere remediación</option>
                      <option value="risk_accepted">Riesgo aceptado</option>
                      <option value="approved">Aprobado</option>
                    </select>
                  </div>
                  <textarea
                    required
                    minLength={10}
                    rows={2}
                    value={rationale}
                    onChange={(e) => setRationale(e.target.value)}
                    placeholder="Justificación motivada (mín. 10 caracteres)..."
                    className="w-full rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-xs text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none"
                  />
                  <button
                    type="submit"
                    disabled={savingReview}
                    className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
                  >
                    {savingReview ? "Guardando..." : "Registrar revisión DPO"}
                  </button>
                </form>
              </section>

              <EvidenceVaultSection entityType="rat" entityId={detail.activity.id} />
            </>
          ) : null}
        </div>
      </aside>
    </div>
  );
}
