import { useCallback, useEffect, useState, type FormEvent } from "react";
import { CheckCircle, Warning, X, XCircle } from "@phosphor-icons/react";

import { addVendorEvent, getVendorAudit } from "../api/vendorsClient";
import type { VendorAuditDetail } from "../types/vendors";
import {
  CHECKLIST_LABELS,
  CRITICALITY_LABELS,
  CRITICALITY_TONES,
  DPA_LABELS,
  DPA_TONES,
} from "../utils/vendorMetrics";
import type { CapaFormPrefill } from "./CapaFormModal";
import { EvidenceVaultSection } from "./EvidenceVaultSection";
import { StatusBadge } from "./StatusBadge";
import { VendorDpaDraftSection } from "./VendorDpaDraftSection";
import { VendorSecuritySection } from "./VendorSecuritySection";
import { VendorTiaSection } from "./VendorTiaSection";

interface VendorDetailDrawerProps {
  vendorId: string | null;
  onClose: () => void;
  onEventAdded: () => Promise<void>;
  onTiaUpdated?: () => Promise<void>;
  onCreateCapa?: (prefill: CapaFormPrefill) => void;
}

export function VendorDetailDrawer({
  vendorId,
  onClose,
  onEventAdded,
  onTiaUpdated,
  onCreateCapa,
}: VendorDetailDrawerProps) {
  const [detail, setDetail] = useState<VendorAuditDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"audit" | "tia" | "security" | "dpa">("audit");

  const [actor, setActor] = useState("DPO Interno");
  const [eventType, setEventType] = useState("review");
  const [notes, setNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [eventError, setEventError] = useState<string | null>(null);

  const loadDetail = useCallback(async (id: string) => {
    setLoading(true);
    setError(null);
    try {
      const res = await getVendorAudit(id);
      setDetail(res.data);
    } catch (err) {
      setDetail(null);
      setError(err instanceof Error ? err.message : "No se pudo cargar la auditoría.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!vendorId) {
      setDetail(null);
      setError(null);
      return;
    }
    setActiveTab("audit");
    void loadDetail(vendorId);
  }, [vendorId, loadDetail]);

  useEffect(() => {
    if (!vendorId) {
      return;
    }
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [vendorId, onClose]);

  if (!vendorId) {
    return null;
  }

  const handleAddEvent = async (e: FormEvent) => {
    e.preventDefault();
    setEventError(null);
    if (notes.trim().length < 10) {
      setEventError("Las notas deben tener al menos 10 caracteres.");
      return;
    }
    setSubmitting(true);
    try {
      await addVendorEvent(vendorId, {
        event_id: `VEV-${Date.now()}`,
        vendor_id: vendorId,
        actor: actor.trim() || "DPO Interno",
        event_type: eventType.trim() || "review",
        notes: notes.trim(),
      });
      setNotes("");
      await loadDetail(vendorId);
      await onEventAdded();
    } catch (err) {
      setEventError(err instanceof Error ? err.message : "No se pudo registrar el evento.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-40 flex justify-end bg-black/40" role="dialog" aria-modal="true">
      <div className="flex h-full w-full max-w-2xl flex-col border-l border-[var(--border)] bg-[var(--surface)]">
        <div className="flex items-start justify-between gap-3 border-b border-[var(--border)] px-5 py-4">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="font-mono text-base font-bold text-[var(--text-primary)]">{vendorId}</h2>
              {detail && (
                <>
                  <StatusBadge tone={DPA_TONES[detail.vendor.dpa_status]}>
                    DPA: {DPA_LABELS[detail.vendor.dpa_status]}
                  </StatusBadge>
                  <StatusBadge tone={CRITICALITY_TONES[detail.vendor.criticality]}>
                    {CRITICALITY_LABELS[detail.vendor.criticality]}
                  </StatusBadge>
                </>
              )}
            </div>
            {detail && (
              <p className="mt-0.5 text-xs text-[var(--text-secondary)]">
                {detail.vendor.name} · {detail.vendor.service_category} · {detail.vendor.country}
              </p>
            )}
          </div>
          <div className="flex shrink-0 items-center gap-2">
            {onCreateCapa && (
              <button
                type="button"
                onClick={() =>
                  onCreateCapa({
                    source_module: "vendors",
                    source_entity_id: vendorId,
                    title: `Regularizar cumplimiento Art. 28 de ${detail?.vendor.name ?? vendorId}`,
                    severity: "high",
                    owner_role: "Legal",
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
              aria-label="Cerrar detalle de encargado"
              className="cursor-pointer rounded border border-[var(--border)] p-1.5 text-[var(--text-primary)] hover:bg-[var(--bg)]"
            >
              <X size={16} aria-hidden="true" />
            </button>
          </div>
        </div>

        <div className="flex gap-1 border-b border-[var(--border)] bg-[var(--bg)] px-5 py-2 text-xs">
          <button
            type="button"
            onClick={() => setActiveTab("audit")}
            className={`cursor-pointer rounded px-3 py-1 font-medium ${
              activeTab === "audit"
                ? "bg-[var(--text-primary)] text-[var(--surface)]"
                : "text-[var(--text-secondary)] hover:bg-[var(--surface)]"
            }`}
          >
            Auditoría Art. 28
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("tia")}
            className={`cursor-pointer rounded px-3 py-1 font-medium ${
              activeTab === "tia"
                ? "bg-[var(--text-primary)] text-[var(--surface)]"
                : "text-[var(--text-secondary)] hover:bg-[var(--surface)]"
            }`}
          >
            Evaluación TIA (Schrems II)
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("security")}
            className={`cursor-pointer rounded px-3 py-1 font-medium ${
              activeTab === "security"
                ? "bg-[var(--text-primary)] text-[var(--surface)]"
                : "text-[var(--text-secondary)] hover:bg-[var(--surface)]"
            }`}
          >
            Seguridad NIS2
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("dpa")}
            className={`cursor-pointer rounded px-3 py-1 font-medium ${
              activeTab === "dpa"
                ? "bg-[var(--text-primary)] text-[var(--surface)]"
                : "text-[var(--text-secondary)] hover:bg-[var(--surface)]"
            }`}
          >
            Borrador DPA
          </button>
        </div>

        <div className="flex-1 space-y-5 overflow-y-auto px-5 py-4 text-xs">
          {loading && <p className="text-[var(--text-secondary)]">Cargando auditoría...</p>}
          {error && (
            <div className="rounded border border-[var(--critical)]/40 bg-[var(--critical)]/10 px-3 py-2 text-[var(--critical)]">
              {error}
            </div>
          )}

          {detail && activeTab === "tia" && (
            <VendorTiaSection
              vendor={detail.vendor}
              assessments={detail.tia_assessments ?? (detail.latest_tia ? [detail.latest_tia] : [])}
              onUpdated={async () => {
                await loadDetail(vendorId);
                if (onTiaUpdated) {
                  await onTiaUpdated();
                }
              }}
            />
          )}

          {detail && activeTab === "security" && (
            <VendorSecuritySection
              vendorId={detail.vendor.id}
              vendorName={detail.vendor.name}
              onUpdated={async () => {
                await loadDetail(vendorId);
                await onEventAdded();
              }}
              onCreateCapa={onCreateCapa}
            />
          )}

          {detail && activeTab === "dpa" && (
            <VendorDpaDraftSection vendorId={detail.vendor.id} />
          )}

          {detail && activeTab === "audit" && (
            <>
              <section className="grid grid-cols-2 gap-3 rounded border border-[var(--border)] bg-[var(--bg)] p-3 sm:grid-cols-3">
                <div>
                  <span className="text-[var(--text-secondary)]">Última evaluación</span>
                  <div className="mt-0.5 font-medium tabular-nums text-[var(--text-primary)]">
                    {detail.vendor.last_assessed_at}
                  </div>
                </div>
                <div>
                  <span className="text-[var(--text-secondary)]">Ciclo revisión</span>
                  <div className="mt-0.5 font-medium tabular-nums text-[var(--text-primary)]">
                    {detail.vendor.dpa_review_cycle_months} meses
                  </div>
                </div>
                <div>
                  <span className="text-[var(--text-secondary)]">Plazo brechas</span>
                  <div className="mt-0.5 font-medium tabular-nums text-[var(--text-primary)]">
                    {detail.vendor.art28_clauses_checklist.breach_notification_hours === null
                      ? "No definido"
                      : `${detail.vendor.art28_clauses_checklist.breach_notification_hours}h`}
                  </div>
                </div>
                <div>
                  <span className="text-[var(--text-secondary)]">Firma DPA</span>
                  <div className="mt-0.5 font-medium tabular-nums text-[var(--text-primary)]">
                    {detail.vendor.dpa_signed_at ?? "Pendiente"}
                  </div>
                </div>
                <div>
                  <span className="text-[var(--text-secondary)]">RAT vinculados</span>
                  <div className="mt-0.5 font-mono font-medium text-[var(--text-primary)]">
                    {detail.vendor.linked_rat_ids.join(", ") || "—"}
                  </div>
                </div>
                <div>
                  <span className="text-[var(--text-secondary)]">Salvaguarda / TIA</span>
                  <div className="mt-0.5 font-medium text-[var(--text-primary)]">
                    {detail.vendor.transfer_safeguard || "—"}
                    {detail.vendor.transfer_documentation_ref
                      ? ` (${detail.vendor.transfer_documentation_ref})`
                      : ""}
                  </div>
                </div>
              </section>

              <section className="space-y-2">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
                  Señales deterministas ({detail.signals.length})
                </h3>
                {detail.signals.length === 0 ? (
                  <p className="rounded border border-[var(--ok)]/30 bg-[var(--ok)]/10 px-3 py-2 text-[var(--ok)]">
                    Sin brechas detectadas frente al Art. 28 RGPD.
                  </p>
                ) : (
                  detail.signals.map((sig, idx) => (
                    <div
                      key={`${sig.rule_triggered}-${idx}`}
                      className={`rounded border p-3 ${
                        sig.severity === "critical"
                          ? "border-[var(--critical)]/40 bg-[var(--critical)]/10"
                          : "border-[var(--warning)]/40 bg-[var(--warning)]/10"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="inline-flex items-center gap-1.5 font-mono font-semibold text-[var(--text-primary)]">
                          <Warning size={14} aria-hidden="true" />
                          {sig.rule_triggered}
                        </span>
                        <StatusBadge tone={sig.severity === "critical" ? "critical" : "warning"}>
                          {sig.legal_ref}
                        </StatusBadge>
                      </div>
                      <p className="mt-1 text-[var(--text-primary)]">{sig.explanation}</p>
                    </div>
                  ))
                )}
              </section>

              <section className="space-y-2">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
                  Checklist Art. 28.3 RGPD
                </h3>
                <ul className="divide-y divide-[var(--border)] rounded border border-[var(--border)] bg-[var(--bg)]">
                  {CHECKLIST_LABELS.map(({ key, label }) => {
                    const ok = detail.vendor.art28_clauses_checklist[key];
                    return (
                      <li key={key} className="flex items-center justify-between px-3 py-2">
                        <span className="text-[var(--text-primary)]">{label}</span>
                        {ok ? (
                          <span className="inline-flex items-center gap-1 text-[var(--ok)]">
                            <CheckCircle size={15} weight="fill" aria-hidden="true" />
                            Cumple
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 text-[var(--critical)]">
                            <XCircle size={15} weight="fill" aria-hidden="true" />
                            Pendiente
                          </span>
                        )}
                      </li>
                    );
                  })}
                </ul>
              </section>

              <section className="space-y-2">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
                  Subencargados ({detail.vendor.subprocessors.length})
                </h3>
                {detail.vendor.subprocessors.length === 0 ? (
                  <p className="text-[var(--text-secondary)]">Sin subencargados declarados.</p>
                ) : (
                  <ul className="space-y-1.5">
                    {detail.vendor.subprocessors.map((sub, i) => (
                      <li
                        key={`${sub.name}-${i}`}
                        className="flex items-center justify-between rounded border border-[var(--border)] bg-[var(--bg)] px-3 py-2"
                      >
                        <div>
                          <div className="font-medium text-[var(--text-primary)]">{sub.name}</div>
                          <div className="text-[11px] text-[var(--text-secondary)]">{sub.purpose}</div>
                        </div>
                        <StatusBadge tone="neutral">{sub.country}</StatusBadge>
                      </li>
                    ))}
                  </ul>
                )}
              </section>

              <section className="space-y-3">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
                  Histórico de evaluaciones ({detail.events.length})
                </h3>
                {detail.events.length === 0 ? (
                  <p className="text-[var(--text-secondary)]">Sin eventos registrados.</p>
                ) : (
                  <ul className="space-y-2">
                    {detail.events.map((ev) => (
                      <li key={ev.event_id} className="rounded border border-[var(--border)] bg-[var(--bg)] p-2.5">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-medium text-[var(--text-primary)]">
                            {ev.event_type} · {ev.actor}
                          </span>
                          <span className="font-mono text-[11px] tabular-nums text-[var(--text-secondary)]">
                            {ev.created_at_utc ? ev.created_at_utc.slice(0, 19).replace("T", " ") : ""}
                          </span>
                        </div>
                        <p className="mt-1 text-[var(--text-secondary)]">{ev.notes}</p>
                      </li>
                    ))}
                  </ul>
                )}
                <form
                  onSubmit={(e) => void handleAddEvent(e)}
                  className="space-y-2 rounded border border-[var(--border)] bg-[var(--bg)] p-3"
                >
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    <input
                      value={actor}
                      onChange={(e) => setActor(e.target.value)}
                      placeholder="Responsable"
                      className="rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-[var(--text-primary)]"
                    />
                    <input
                      value={eventType}
                      onChange={(e) => setEventType(e.target.value)}
                      placeholder="Tipo (ej. dpa_signed, audit)"
                      className="rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-[var(--text-primary)]"
                    />
                  </div>
                  <textarea
                    rows={2}
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    placeholder="Notas de revisión (mínimo 10 caracteres)"
                    className="w-full rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-[var(--text-primary)]"
                  />
                  {eventError && <p className="text-[var(--critical)]">{eventError}</p>}
                  <button
                    type="submit"
                    disabled={submitting}
                    className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 font-medium text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
                  >
                    {submitting ? "Guardando..." : "Registrar evento"}
                  </button>
                </form>
              </section>

              <EvidenceVaultSection entityType="vendors" entityId={detail.vendor.id} />
            </>
          )}
        </div>
      </div>
    </div>
  );
}
