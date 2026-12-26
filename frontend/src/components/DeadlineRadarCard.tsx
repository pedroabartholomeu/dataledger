import { useEffect, useState } from "react";
import { CalendarCheck, DownloadSimple } from "@phosphor-icons/react";

import { downloadRadarIcs, fetchDeadlineRadar } from "../api/productivityClient";
import type { DeadlineRadarItem } from "../types/productivity";
import type { AppViewId } from "../utils/navigation";

interface DeadlineRadarCardProps {
  onNavigate: (view: AppViewId) => void;
}

const SOURCE_LABELS: Record<DeadlineRadarItem["source"], string> = {
  dsar: "DSAR",
  incidents: "SOC↔DPO",
  retention: "Retención",
  training: "Formación",
  vendors: "Proveedor",
  capa: "CAPA",
};

export function DeadlineRadarCard({ onNavigate }: DeadlineRadarCardProps) {
  const [items, setItems] = useState<DeadlineRadarItem[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setLoading(true);
    fetchDeadlineRadar(30)
      .then(setItems)
      .catch(() => setItems([]))
      .finally(() => setLoading(false));
  }, []);

  return (
    <section className="rounded border border-[var(--border)] bg-[var(--surface)] p-4">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border)] pb-3">
        <div className="flex items-center gap-2">
          <CalendarCheck size={16} className="text-[var(--text-secondary)]" aria-hidden="true" />
          <div>
            <h3 className="font-heading text-sm font-bold text-[var(--text-primary)]">
              Radar de Vencimientos (Próximos 30 días)
            </h3>
            <p className="text-xs text-[var(--text-secondary)]">
              Plazos agregados de DSAR, incidentes, retención Art. 32, formación, proveedores y CAPA.
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => void downloadRadarIcs(30)}
          className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--surface)]"
        >
          <DownloadSimple size={14} aria-hidden="true" />
          Exportar calendario (.ics)
        </button>
      </div>

      {loading ? (
        <p className="py-4 text-center text-xs text-[var(--text-secondary)]">Calculando plazos...</p>
      ) : items.length === 0 ? (
        <p className="py-4 text-center text-xs text-[var(--text-secondary)]">
          Sin vencimientos próximos ni atrasados en los próximos 30 días.
        </p>
      ) : (
        <div className="mt-3 max-h-[260px] divide-y divide-[var(--border)] overflow-y-auto">
          {items.map((item) => {
            const cls =
              item.severity === "overdue"
                ? "border-red-600/40 bg-red-500/10 text-red-700 dark:border-red-400/45 dark:text-red-300"
                : item.severity === "urgent"
                  ? "border-amber-500/50 bg-amber-500/15 text-amber-800 dark:border-amber-400/50 dark:text-amber-300"
                  : "border-[var(--border)] bg-[var(--bg)] text-[var(--text-secondary)]";
            const dayText =
              item.days_remaining < 0
                ? `${Math.abs(item.days_remaining)}d venc.`
                : item.days_remaining === 0
                  ? "Hoy"
                  : `${item.days_remaining}d`;
            return (
              <button
                key={item.item_id}
                type="button"
                onClick={() => onNavigate(item.target_route as AppViewId)}
                className="flex w-full cursor-pointer items-center justify-between gap-2 py-2 text-left text-xs hover:bg-[var(--bg)]/60"
              >
                <div className="min-w-0 flex-1">
                  <span className="rounded border border-[var(--border)] bg-[var(--bg)] px-1.5 py-0.5 text-[10px] font-medium text-[var(--text-secondary)]">
                    {SOURCE_LABELS[item.source]}
                  </span>
                  <span className="ml-2 font-medium text-[var(--text-primary)]">{item.title}</span>
                </div>
                <div className="flex shrink-0 items-center gap-2">
                  <span className="font-mono text-[11px] tabular-nums text-[var(--text-secondary)]">
                    {item.due_date}
                  </span>
                  <span className={`rounded border px-1.5 py-0.5 font-mono text-[10px] font-semibold tabular-nums ${cls}`}>
                    {dayText}
                  </span>
                </div>
              </button>
            );
          })}
        </div>
      )}
    </section>
  );
}
