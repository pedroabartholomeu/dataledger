import { useCallback, useEffect, useState } from "react";
import { ArrowsLeftRight, CalendarBlank, DownloadSimple, FilePdf, FileText } from "@phosphor-icons/react";

import {
  downloadAnnualReport,
  fetchAuditSnapshotDiff,
  listAuditSnapshots,
} from "../api/annualReportClient";
import type { AuditSnapshotDiff, AuditSnapshotRecord } from "../types/annualReport";
import { LegalArticleTag } from "./LegalArticleTag";
import { StatusBadge } from "./StatusBadge";

interface AnnualReportAndDiffSectionProps {
  activeWorkspace: string;
  onNotify?: (message: string) => void;
}

function defaultRange(mode: "last_12m" | "current_year"): { start: string; end: string } {
  const today = new Date();
  const end = today.toISOString().slice(0, 10);
  if (mode === "current_year") {
    return { start: `${today.getUTCFullYear()}-01-01`, end };
  }
  const past = new Date(today.getTime() - 365 * 24 * 60 * 60 * 1000);
  return { start: past.toISOString().slice(0, 10), end };
}

function formatDelta(val: number, suffix = ""): string {
  if (val > 0) return `+${val}${suffix}`;
  return `${val}${suffix}`;
}

export function AnnualReportAndDiffSection({
  activeWorkspace,
  onNotify,
}: AnnualReportAndDiffSectionProps) {
  const initial = defaultRange("last_12m");
  const [startDate, setStartDate] = useState(initial.start);
  const [endDate, setEndDate] = useState(initial.end);
  const [busy, setBusy] = useState<"pdf" | "markdown" | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [snapshots, setSnapshots] = useState<AuditSnapshotRecord[]>([]);
  const [selectedSnapshotId, setSelectedSnapshotId] = useState<string>("");
  const [diff, setDiff] = useState<AuditSnapshotDiff | null>(null);

  const loadSnapshots = useCallback(async () => {
    try {
      const list = await listAuditSnapshots();
      setSnapshots(list);
      if (list.length > 0) {
        setSelectedSnapshotId((prev) => (prev && list.some((s) => s.snapshot_id === prev) ? prev : list[0].snapshot_id));
      } else {
        setSelectedSnapshotId("");
        setDiff(null);
      }
    } catch {
      setSnapshots([]);
    }
  }, []);

  useEffect(() => {
    void loadSnapshots();
  }, [loadSnapshots, activeWorkspace]);

  useEffect(() => {
    if (!selectedSnapshotId) {
      setDiff(null);
      return;
    }
    void fetchAuditSnapshotDiff(selectedSnapshotId)
      .then(setDiff)
      .catch(() => setDiff(null));
  }, [selectedSnapshotId]);

  const handleExport = async (format: "pdf" | "markdown") => {
    setBusy(format);
    setError(null);
    try {
      await downloadAnnualReport(format, startDate, endDate);
      await loadSnapshots();
      onNotify?.(`Memoria Anual del DPO (${format.toUpperCase()}) descargada y sellada en Libro Mayor.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo generar la Memoria Anual.");
    } finally {
      setBusy(null);
    }
  };

  return (
    <section className="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <div className="rounded border border-[var(--border)] bg-[var(--surface)] p-4">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border)] pb-3">
          <div className="flex items-center gap-2">
            <CalendarBlank size={16} className="text-[var(--text-primary)]" aria-hidden="true" />
            <h3 className="font-heading text-sm font-bold text-[var(--text-primary)]">
              Memoria Anual del DPO
            </h3>
          </div>
          <LegalArticleTag label="Art. 38.3 RGPD" />
        </div>
        <p className="mt-2 text-xs text-[var(--text-secondary)]">
          Informe consolidado para Alta Dirección: 5 pilares, Matriz Multinormativa, DSAR, incidentes, terceros, CAPA, formación, dictámenes con riesgo asumido y verificación SHA-256.
        </p>

        <div className="mt-3 flex flex-wrap gap-1.5">
          <button
            type="button"
            onClick={() => {
              const r = defaultRange("last_12m");
              setStartDate(r.start);
              setEndDate(r.end);
            }}
            className="cursor-pointer rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-[11px] text-[var(--text-primary)] hover:bg-[var(--surface)]"
          >
            Últimos 12 meses
          </button>
          <button
            type="button"
            onClick={() => {
              const r = defaultRange("current_year");
              setStartDate(r.start);
              setEndDate(r.end);
            }}
            className="cursor-pointer rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-[11px] text-[var(--text-primary)] hover:bg-[var(--surface)]"
          >
            Año natural en curso
          </button>
        </div>

        <div className="mt-3 grid grid-cols-2 gap-2 text-xs">
          <label className="block">
            <span className="text-[10px] font-semibold uppercase text-[var(--text-secondary)]">Desde</span>
            <input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-[var(--text-primary)]"
            />
          </label>
          <label className="block">
            <span className="text-[10px] font-semibold uppercase text-[var(--text-secondary)]">Hasta</span>
            <input
              type="date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-[var(--text-primary)]"
            />
          </label>
        </div>

        <div className="mt-4 flex flex-wrap gap-2">
          <button
            type="button"
            disabled={busy !== null}
            onClick={() => void handleExport("pdf")}
            className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
          >
            <FilePdf size={14} aria-hidden="true" />
            {busy === "pdf" ? "Generando PDF..." : "Memoria Anual (PDF A4)"}
          </button>
          <button
            type="button"
            disabled={busy !== null}
            onClick={() => void handleExport("markdown")}
            className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--border)] bg-[var(--bg)] px-3 py-1.5 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--surface)] disabled:opacity-50"
          >
            <FileText size={14} aria-hidden="true" />
            {busy === "markdown" ? "Generando..." : "Markdown (.md)"}
          </button>
        </div>
        {error && <p className="mt-2 text-xs text-[var(--critical)]">{error}</p>}
      </div>

      <div className="rounded border border-[var(--border)] bg-[var(--surface)] p-4">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border)] pb-3">
          <div className="flex items-center gap-2">
            <ArrowsLeftRight size={16} className="text-[var(--text-primary)]" aria-hidden="true" />
            <h3 className="font-heading text-sm font-bold text-[var(--text-primary)]">
              Comparador de Auditorías (Diff)
            </h3>
          </div>
          <StatusBadge tone="neutral">{snapshots.length} snapshots</StatusBadge>
        </div>

        {snapshots.length === 0 ? (
          <p className="mt-3 text-xs text-[var(--text-secondary)]">
            Exporta un Dossier AEPD (.zip) o una Memoria Anual para guardar la primera instantánea de auditoría y medir la evolución frente al estado actual.
          </p>
        ) : (
          <>
            <div className="mt-3">
              <label className="block text-[10px] font-semibold uppercase text-[var(--text-secondary)]">
                Comparar estado actual frente a snapshot histórico
              </label>
              <select
                value={selectedSnapshotId}
                onChange={(e) => setSelectedSnapshotId(e.target.value)}
                className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 font-mono text-xs text-[var(--text-primary)]"
              >
                {snapshots.map((snap) => (
                  <option key={snap.snapshot_id} value={snap.snapshot_id}>
                    {snap.snapshot_id} · {snap.source_type === "dossier_zip" ? "Dossier AEPD" : "Memoria Anual"} · {snap.created_at_utc.slice(0, 16).replace("T", " ")} UTC
                  </option>
                ))}
              </select>
            </div>

            {diff && (
              <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-3">
                <div className="rounded border border-[var(--border)] bg-[var(--bg)] p-2">
                  <p className="text-[10px] uppercase text-[var(--text-secondary)]">Score Global</p>
                  <p className={`mt-0.5 font-heading text-base font-bold tabular-nums ${diff.crosswalk_score_delta >= 0 ? "text-[var(--ok)]" : "text-[var(--critical)]"}`}>
                    {formatDelta(diff.crosswalk_score_delta, " pp")}
                  </p>
                </div>
                <div className="rounded border border-[var(--border)] bg-[var(--bg)] p-2">
                  <p className="text-[10px] uppercase text-[var(--text-secondary)]">Tratamientos RAT</p>
                  <p className="mt-0.5 font-heading text-base font-bold tabular-nums text-[var(--text-primary)]">
                    {formatDelta(diff.rat_delta)}
                  </p>
                </div>
                <div className="rounded border border-[var(--border)] bg-[var(--bg)] p-2">
                  <p className="text-[10px] uppercase text-[var(--text-secondary)]">CAPA cerradas</p>
                  <p className="mt-0.5 font-heading text-base font-bold tabular-nums text-[var(--text-primary)]">
                    {formatDelta(diff.capa_closed_delta)}
                  </p>
                </div>
                <div className="rounded border border-[var(--border)] bg-[var(--bg)] p-2">
                  <p className="text-[10px] uppercase text-[var(--text-secondary)]">Brechas Crosswalk</p>
                  <p className={`mt-0.5 font-heading text-base font-bold tabular-nums ${diff.crosswalk_gaps_delta <= 0 ? "text-[var(--ok)]" : "text-[var(--critical)]"}`}>
                    {formatDelta(diff.crosswalk_gaps_delta)}
                  </p>
                </div>
                <div className="rounded border border-[var(--border)] bg-[var(--bg)] p-2">
                  <p className="text-[10px] uppercase text-[var(--text-secondary)]">Prov. DPA firmados</p>
                  <p className="mt-0.5 font-heading text-base font-bold tabular-nums text-[var(--text-primary)]">
                    {formatDelta(diff.vendors_regularized_delta)}
                  </p>
                </div>
                <div className="rounded border border-[var(--border)] bg-[var(--bg)] p-2">
                  <p className="text-[10px] uppercase text-[var(--text-secondary)]">Evidencias Bóveda</p>
                  <p className="mt-0.5 font-heading text-base font-bold tabular-nums text-[var(--text-primary)]">
                    {formatDelta(diff.evidences_delta)}
                  </p>
                </div>
              </div>
            )}
            {diff && diff.rat_added_ids.length > 0 && (
              <p className="mt-2 text-[11px] text-[var(--text-secondary)]">
                <DownloadSimple size={11} className="mr-1 inline" aria-hidden="true" />
                RAT incorporados desde {diff.baseline_snapshot_id}:{" "}
                <span className="font-mono text-[var(--text-primary)]">
                  {diff.rat_added_ids.join(", ")}
                </span>
              </p>
            )}
          </>
        )}
      </div>
    </section>
  );
}
