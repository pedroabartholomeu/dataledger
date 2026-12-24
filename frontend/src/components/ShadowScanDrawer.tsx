import { useEffect, useState, type FormEvent } from "react";
import { DownloadSimple, Plus, X } from "@phosphor-icons/react";

import { ApiError } from "../api/ratClient";
import { downloadShadowExport, recordDisposition } from "../api/shadowClient";
import type { ExportFormat } from "../types/rat";
import type { DispositionStatus, ShadowDataScanRecord } from "../types/shadow";
import { formatBytes } from "../utils/shadowMetrics";
import { StatusBadge, type BadgeTone } from "./StatusBadge";

interface ShadowScanDrawerProps {
  scan: ShadowDataScanRecord | null;
  onClose: () => void;
  onUpdated: (updated: ShadowDataScanRecord) => Promise<void>;
  onCreateRatDraft: (scan: ShadowDataScanRecord) => void;
}

const SEVERITY_META: Record<string, { label: string; tone: BadgeTone }> = {
  critical: { label: "Crítica", tone: "critical" },
  high: { label: "Alta", tone: "warning" },
  medium: { label: "Media", tone: "accent" },
};

const DISPOSITION_META: Record<DispositionStatus, { label: string; tone: BadgeTone }> = {
  pending: { label: "Pendiente", tone: "warning" },
  confirmed_shadow_data: { label: "Shadow Data confirmado", tone: "critical" },
  mapped_to_rat: { label: "Mapeado a RAT", tone: "ok" },
  false_positive: { label: "Falso positivo", tone: "neutral" },
};

export function ShadowScanDrawer({
  scan,
  onClose,
  onUpdated,
  onCreateRatDraft,
}: ShadowScanDrawerProps) {
  const [decision, setDecision] = useState<"confirmed_shadow_data" | "mapped_to_rat" | "false_positive">(
    "confirmed_shadow_data",
  );
  const [reviewer, setReviewer] = useState("DPO Interno");
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [exporting, setExporting] = useState<ExportFormat | null>(null);

  useEffect(() => {
    if (!scan) {
      return;
    }
    setError(null);
    setNote(scan.review_note ?? "");
    setReviewer(scan.reviewed_by ?? "DPO Interno");
    if (scan.dpo_disposition !== "pending") {
      setDecision(scan.dpo_disposition);
    } else {
      setDecision("confirmed_shadow_data");
    }
  }, [scan]);

  useEffect(() => {
    if (!scan) {
      return;
    }
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [scan, onClose]);

  if (!scan) {
    return null;
  }

  const handleExport = async (format: ExportFormat) => {
    setExporting(format);
    setError(null);
    try {
      await downloadShadowExport(scan.scan_id, format);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo exportar el escaneo.");
    } finally {
      setExporting(null);
    }
  };

  const handleDispositionSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const updated = await recordDisposition(scan.scan_id, {
        dpo_disposition: decision,
        reviewed_by: reviewer.trim(),
        review_note: note.trim(),
      });
      await onUpdated(updated);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("No se pudo guardar la disposición DPO.");
      }
    } finally {
      setSaving(false);
    }
  };

  const dispMeta = DISPOSITION_META[scan.dpo_disposition];

  return (
    <div
      className="fixed inset-0 z-40 flex justify-end bg-black/45"
      role="dialog"
      aria-modal="true"
      aria-label={`Detalle de escaneo ${scan.scan_id}`}
      onClick={onClose}
    >
      <aside
        className="flex h-full w-full max-w-3xl flex-col border-l border-[var(--border)] bg-[var(--surface)]"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[var(--border)] px-5 py-4">
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <span className="font-mono text-[11px] text-[var(--text-secondary)] tabular-nums">
                {scan.scan_id}
              </span>
              <StatusBadge tone={dispMeta.tone}>{dispMeta.label}</StatusBadge>
            </div>
            <h2 className="mt-0.5 font-heading text-lg font-bold text-[var(--text-primary)]">
              {scan.filename_sanitized}
            </h2>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="inline-flex items-center rounded border border-[var(--border)] bg-[var(--bg)] p-0.5">
              <span className="inline-flex items-center px-1.5 text-[var(--text-secondary)]">
                <DownloadSimple size={13} aria-hidden="true" />
              </span>
              {(["csv", "markdown", "json"] as ExportFormat[]).map((fmt) => (
                <button
                  key={fmt}
                  type="button"
                  disabled={exporting !== null}
                  onClick={() => handleExport(fmt)}
                  className="cursor-pointer rounded px-2 py-1 text-[11px] font-medium text-[var(--text-primary)] uppercase hover:bg-[var(--surface)] disabled:opacity-50"
                >
                  {exporting === fmt ? "..." : fmt === "markdown" ? "MD" : fmt}
                </button>
              ))}
            </div>

            <button
              type="button"
              onClick={() => onCreateRatDraft(scan)}
              className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-2.5 py-1.5 text-[11px] font-medium text-[var(--surface)] hover:opacity-90"
            >
              <Plus size={13} weight="bold" aria-hidden="true" />
              Crear borrador en RAT
            </button>

            <button
              type="button"
              onClick={onClose}
              aria-label="Cerrar panel de Shadow Data"
              className="inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded border border-[var(--border)] text-[var(--text-primary)] hover:bg-[var(--bg)]"
            >
              <X size={16} aria-hidden="true" />
            </button>
          </div>
        </div>

        <div className="flex-1 space-y-6 overflow-y-auto px-5 py-4 text-xs">
          {error && (
            <div className="rounded border border-[var(--critical)]/40 bg-[var(--critical)]/10 p-3 text-[var(--critical)]">
              {error}
            </div>
          )}

          <section>
            <h3 className="font-heading text-sm font-semibold text-[var(--text-primary)]">
              1. Metadatos del análisis (cero filas crudas almacenadas)
            </h3>
            <dl className="mt-2 grid grid-cols-1 gap-2 rounded border border-[var(--border)] bg-[var(--bg)] p-3 sm:grid-cols-2">
              <div>
                <dt className="text-[11px] text-[var(--text-secondary)]">Formato / Tamaño</dt>
                <dd className="text-[var(--text-primary)] uppercase tabular-nums">
                  {scan.file_format} · {formatBytes(scan.file_size_bytes)}
                </dd>
              </div>
              <div>
                <dt className="text-[11px] text-[var(--text-secondary)]">Filas muestreadas / Columnas</dt>
                <dd className="text-[var(--text-primary)] tabular-nums">
                  {scan.rows_sampled} / {scan.columns_analyzed}
                </dd>
              </div>
              <div>
                <dt className="text-[11px] text-[var(--text-secondary)]">Departamento / RAT vinculado</dt>
                <dd className="text-[var(--text-primary)]">
                  {scan.department_declared || "—"} / {scan.linked_rat_id || "—"}
                </dd>
              </div>
              <div>
                <dt className="text-[11px] text-[var(--text-secondary)]">Reglas Shadow Data</dt>
                <dd className="font-mono text-[11px] text-[var(--text-primary)]">v{scan.rules_version}</dd>
              </div>
              <div className="sm:col-span-2">
                <dt className="text-[11px] text-[var(--text-secondary)]">SHA-256 del archivo analizado</dt>
                <dd className="break-all font-mono text-[11px] text-[var(--text-primary)]">{scan.file_sha256}</dd>
              </div>
            </dl>
          </section>

          <section>
            <h3 className="font-heading text-sm font-semibold text-[var(--text-primary)]">
              2. Columnas con indicios PII ({scan.column_findings.length})
            </h3>
            {scan.column_findings.length === 0 ? (
              <p className="mt-2 rounded border border-[var(--border)] bg-[var(--bg)] p-3 text-[var(--text-secondary)]">
                No se detectaron columnas con patrones ni palabras clave PII.
              </p>
            ) : (
              <div className="mt-2 overflow-x-auto rounded border border-[var(--border)]">
                <table className="w-full min-w-[600px] border-collapse text-left text-xs">
                  <thead>
                    <tr className="border-b border-[var(--border)] bg-[var(--bg)]/60 text-[11px] text-[var(--text-secondary)] uppercase">
                      <th className="px-3 py-2">Columna</th>
                      <th className="px-3 py-2">Tipos PII</th>
                      <th className="px-3 py-2">Categoría RAT</th>
                      <th className="px-3 py-2 text-right">Ratio</th>
                      <th className="px-3 py-2">Art. 9</th>
                      <th className="px-3 py-2">Confianza</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border)]">
                    {scan.column_findings.map((col, idx) => (
                      <tr key={`${col.sheet_name}-${col.column_name}-${idx}`}>
                        <td className="px-3 py-2 font-mono text-[11px] text-[var(--text-primary)]">
                          {col.column_name}
                        </td>
                        <td className="px-3 py-2 text-[11px] text-[var(--text-secondary)]">
                          {col.detected_pii_types.join(", ")}
                        </td>
                        <td className="px-3 py-2 text-[var(--text-primary)]">{col.inferred_rat_category}</td>
                        <td className="px-3 py-2 text-right tabular-nums text-[var(--text-secondary)]">
                          {Math.round(col.match_ratio * 100)}%
                        </td>
                        <td className="px-3 py-2">
                          <StatusBadge tone={col.is_special_category_art9 ? "critical" : "neutral"}>
                            {col.is_special_category_art9 ? "Sí" : "No"}
                          </StatusBadge>
                        </td>
                        <td className="px-3 py-2">
                          <StatusBadge tone={col.confidence === "high" ? "accent" : "neutral"}>
                            {col.confidence}
                          </StatusBadge>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          <section>
            <div className="flex items-center justify-between gap-2">
              <h3 className="font-heading text-sm font-semibold text-[var(--text-primary)]">
                3. Hallazgos frente al RAT ({scan.shadow_findings.length})
              </h3>
              <StatusBadge tone="neutral">Validación humana requerida</StatusBadge>
            </div>
            {scan.shadow_findings.length === 0 ? (
              <p className="mt-2 rounded border border-[var(--ok)]/30 bg-[var(--ok)]/10 p-3 text-[var(--ok)]">
                Sin desviaciones ni señales de Shadow Data frente al RAT.
              </p>
            ) : (
              <div className="mt-2 space-y-2">
                {scan.shadow_findings.map((finding) => {
                  const sev = SEVERITY_META[finding.severity] ?? SEVERITY_META.medium;
                  return (
                    <div key={finding.finding_id} className="rounded border border-[var(--border)] bg-[var(--bg)] p-3">
                      <div className="flex flex-wrap items-center gap-2">
                        <StatusBadge tone={sev.tone}>{sev.label}</StatusBadge>
                        <span className="font-mono text-[11px] font-medium text-[var(--text-primary)]">
                          {finding.rule_triggered}
                        </span>
                        {finding.column_name && (
                          <span className="font-mono text-[11px] text-[var(--text-secondary)]">
                            {finding.column_name}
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
              4. Disposición DPO
            </h3>
            <form onSubmit={handleDispositionSubmit} className="mt-2 space-y-2.5 rounded border border-[var(--border)] bg-[var(--bg)] p-3">
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                <input
                  type="text"
                  required
                  minLength={2}
                  value={reviewer}
                  onChange={(e) => setReviewer(e.target.value)}
                  placeholder="Responsable DPO"
                  className="rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-xs text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none"
                />
                <select
                  value={decision}
                  onChange={(e) =>
                    setDecision(e.target.value as "confirmed_shadow_data" | "mapped_to_rat" | "false_positive")
                  }
                  className="rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-xs text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none"
                >
                  <option value="confirmed_shadow_data">Shadow Data confirmado</option>
                  <option value="mapped_to_rat">Mapeado a RAT</option>
                  <option value="false_positive">Falso positivo</option>
                </select>
              </div>
              <textarea
                required
                minLength={10}
                rows={2}
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder="Justificación de la disposición (mín. 10 caracteres)..."
                className="w-full rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-xs text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none"
              />
              <button
                type="submit"
                disabled={saving}
                className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
              >
                {saving ? "Guardando..." : "Guardar disposición DPO"}
              </button>
            </form>
          </section>
        </div>
      </aside>
    </div>
  );
}
