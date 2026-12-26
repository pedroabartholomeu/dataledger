import { useCallback, useEffect, useMemo, useState } from "react";
import { ArrowSquareOut, DownloadSimple, Plus } from "@phosphor-icons/react";

import { downloadCrosswalkExport, fetchCrosswalkMatrix } from "../api/crosswalkClient";
import type {
  ControlStatus,
  CrosswalkControlResult,
  CrosswalkMatrixResult,
  FrameworkId,
} from "../types/crosswalk";
import type { AppViewId } from "../utils/navigation";
import { AnimatedNumber } from "./AnimatedNumber";
import type { CapaFormPrefill } from "./CapaFormModal";
import { LegalArticleTag } from "./LegalArticleTag";

interface CrosswalkPanelProps {
  connected: boolean;
  onNavigate: (view: AppViewId) => void;
  onCreateCapaFromCrosswalk: (prefill: CapaFormPrefill) => void;
}

const STATUS_META: Record<ControlStatus, { label: string; cls: string }> = {
  covered: {
    label: "Cubierto",
    cls: "border-emerald-600/40 bg-emerald-500/10 text-emerald-800 dark:border-emerald-400/40 dark:bg-emerald-400/15 dark:text-emerald-300",
  },
  partial: {
    label: "Parcial",
    cls: "border-amber-500/50 bg-amber-500/15 text-amber-800 dark:border-amber-400/50 dark:bg-amber-400/15 dark:text-amber-300",
  },
  gap: {
    label: "Brecha",
    cls: "border-red-600/40 bg-red-500/10 text-red-700 dark:border-red-400/45 dark:bg-red-400/15 dark:text-red-300",
  },
  not_applicable: {
    label: "N/A",
    cls: "border-[var(--border)] bg-[var(--bg)] text-[var(--text-secondary)]",
  },
};

export function CrosswalkPanel({
  connected,
  onNavigate,
  onCreateCapaFromCrosswalk,
}: CrosswalkPanelProps) {
  const [matrix, setMatrix] = useState<CrosswalkMatrixResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [frameworkFilter, setFrameworkFilter] = useState<FrameworkId | "ALL">("ALL");
  const [statusFilter, setStatusFilter] = useState<ControlStatus | "ALL">("ALL");

  const load = useCallback(async () => {
    if (!connected) return;
    setLoading(true);
    setError(null);
    try {
      setMatrix(await fetchCrosswalkMatrix());
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo cargar la matriz multinormativa.");
    } finally {
      setLoading(false);
    }
  }, [connected]);

  useEffect(() => {
    void load();
  }, [load]);

  const filteredControls = useMemo(() => {
    if (!matrix) return [];
    return matrix.controls.filter((c) => {
      const fwOk =
        frameworkFilter === "ALL" ||
        c.mapped_frameworks.some((m) => m.framework === frameworkFilter);
      const stOk = statusFilter === "ALL" || c.status === statusFilter;
      return fwOk && stOk;
    });
  }, [matrix, frameworkFilter, statusFilter]);

  const handleOpenCapa = (c: CrosswalkControlResult) => {
    onCreateCapaFromCrosswalk({
      title: c.suggested_capa_title,
      description: c.open_gaps_summary,
      source_module: "crosswalk",
      source_entity_id: c.control_id,
      severity: c.suggested_capa_severity,
      owner_role: "DPO",
    });
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="font-heading text-base font-bold text-[var(--text-primary)]">
            Matriz de Cobertura Multinormativa (Compliance Crosswalk)
          </h2>
          <p className="text-xs text-[var(--text-secondary)]">
            Evaluación en vivo de 16 controles sobre RGPD, LOPDGDD, NIS2, ENS y EU AI Act.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => void downloadCrosswalkExport("csv")}
            className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-1.5 text-xs font-medium text-[var(--text-primary)]"
          >
            <DownloadSimple size={14} />
            CSV
          </button>
          <button
            type="button"
            onClick={() => void downloadCrosswalkExport("pdf")}
            className="inline-flex cursor-pointer items-center gap-1 rounded bg-[var(--text-primary)] px-2.5 py-1.5 text-xs font-medium text-[var(--surface)]"
          >
            <DownloadSimple size={14} />
            PDF
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded border border-[var(--critical)] bg-[var(--surface)] px-3 py-2 text-xs text-[var(--critical)]">
          {error}
        </div>
      )}

      {matrix && (
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {matrix.framework_scores.map((fw) => {
            const active = frameworkFilter === fw.framework;
            return (
              <button
                key={fw.framework}
                type="button"
                onClick={() => setFrameworkFilter(active ? "ALL" : fw.framework)}
                className={`card-interactive cursor-pointer rounded border p-3 text-left ${
                  active
                    ? "border-[var(--text-primary)] bg-[var(--text-primary)] text-[var(--surface)]"
                    : "border-[var(--border)] bg-[var(--surface)] text-[var(--text-primary)] hover:bg-[var(--bg)]"
                }`}
              >
                <p
                  className={`truncate text-[11px] ${
                    active ? "text-[var(--surface)]/80" : "text-[var(--text-secondary)]"
                  }`}
                >
                  {fw.label}
                </p>
                <p className="mt-1 font-heading text-xl font-bold tabular-nums">
                  <AnimatedNumber value={fw.coverage_pct} format={(v) => `${v.toFixed(1)}%`} />
                </p>
                <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded bg-black/15">
                  <div
                    className={`h-full ${active ? "bg-[var(--surface)]" : "bg-[var(--text-primary)]"}`}
                    style={{ width: `${Math.min(100, fw.coverage_pct)}%` }}
                  />
                </div>
                <p
                  className={`mt-1 text-[10px] tabular-nums ${
                    active ? "text-[var(--surface)]/80" : "text-[var(--text-secondary)]"
                  }`}
                >
                  {fw.covered_count} cub. · {fw.partial_count} parc. · {fw.gap_count} brechas
                </p>
              </button>
            );
          })}
        </div>
      )}

      <div className="flex flex-wrap items-center gap-2">
        {(["ALL", "covered", "partial", "gap", "not_applicable"] as const).map((st) => (
          <button
            key={st}
            type="button"
            onClick={() => setStatusFilter(st)}
            className={`cursor-pointer rounded border px-2.5 py-1 text-xs font-medium ${
              statusFilter === st
                ? "border-[var(--text-primary)] bg-[var(--text-primary)] text-[var(--surface)]"
                : "border-[var(--border)] bg-[var(--surface)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            }`}
          >
            {st === "ALL" ? "Todos los estados" : STATUS_META[st].label}
          </button>
        ))}
        {frameworkFilter !== "ALL" && (
          <button
            type="button"
            onClick={() => setFrameworkFilter("ALL")}
            className="cursor-pointer rounded border border-[var(--border)] px-2 py-1 text-xs text-[var(--text-secondary)]"
          >
            Limpiar marco ({frameworkFilter})
          </button>
        )}
      </div>

      <div className="max-h-[65vh] overflow-auto rounded border border-[var(--border)] bg-[var(--surface)]">
        <table className="w-full text-left text-xs">
          <thead className="sticky top-0 z-10 border-b border-[var(--border)] bg-[var(--bg)] text-[11px] text-[var(--text-secondary)]">
            <tr>
              <th className="px-3 py-2">ID</th>
              <th className="px-3 py-2">Control y Brecha</th>
              <th className="px-3 py-2">Estado</th>
              <th className="px-3 py-2 text-right">Cob.</th>
              <th className="px-3 py-2">Marcos y Artículos</th>
              <th className="px-3 py-2 text-right">Acciones</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--border)]">
            {loading && !matrix ? (
              <tr>
                <td colSpan={6} className="px-3 py-6 text-center text-[var(--text-secondary)]">
                  Evaluando 16 controles multinormativos...
                </td>
              </tr>
            ) : (
              filteredControls.map((c) => {
                const stMeta = STATUS_META[c.status];
                return (
                  <tr key={c.control_id} className="align-top">
                    <td className="px-3 py-2.5 font-mono text-[11px] whitespace-nowrap text-[var(--text-secondary)]">
                      {c.control_id}
                    </td>
                    <td className="px-3 py-2.5">
                      <p className="font-medium text-[var(--text-primary)]">{c.title}</p>
                      <p className="mt-0.5 text-[11px] text-[var(--text-secondary)]">
                        {c.open_gaps_summary}
                      </p>
                    </td>
                    <td className="px-3 py-2.5 whitespace-nowrap">
                      <span className={`rounded border px-2 py-0.5 text-[11px] font-medium ${stMeta.cls}`}>
                        {stMeta.label}
                      </span>
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono tabular-nums text-[var(--text-primary)]">
                      {c.status === "not_applicable" ? "—" : `${c.coverage_pct.toFixed(0)}%`}
                    </td>
                    <td className="px-3 py-2.5">
                      <div className="flex flex-wrap gap-1">
                        {c.mapped_frameworks.map((m, idx) => (
                          <LegalArticleTag
                            key={`${c.control_id}-${idx}`}
                            framework={m.framework}
                            reference={m.reference}
                            label={`${m.framework} ${m.reference}`}
                          />
                        ))}
                      </div>
                    </td>
                    <td className="px-3 py-2.5 text-right whitespace-nowrap">
                      <div className="inline-flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => onNavigate(c.target_route as AppViewId)}
                          className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-[11px] text-[var(--text-primary)]"
                        >
                          <ArrowSquareOut size={12} />
                          Ir
                        </button>
                        {c.can_create_capa && (
                          <button
                            type="button"
                            onClick={() => handleOpenCapa(c)}
                            className="inline-flex cursor-pointer items-center gap-1 rounded bg-[var(--text-primary)] px-2 py-1 text-[11px] text-[var(--surface)]"
                          >
                            <Plus size={12} />
                            CAPA
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
