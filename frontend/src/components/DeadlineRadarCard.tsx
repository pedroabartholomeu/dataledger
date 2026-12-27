import { useEffect, useState } from "react";
import { CalendarCheck, CaretDown, DownloadSimple } from "@phosphor-icons/react";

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
  const [expanded, setExpanded] = useState(false);

  useEffect(() => {
    setLoading(true);
    fetchDeadlineRadar(30)
      .then(setItems)
      .catch(() => setItems([]))
      .finally(() => setLoading(false));
  }, []);

  const overdueCount = items.filter(
    (item) => item.severity === "overdue" || item.days_remaining < 0,
  ).length;
  const upcomingCount = items.length - overdueCount;

  return (
    <section className="rounded border border-[var(--border)] bg-[var(--surface)] px-3.5 py-2.5">
      <div className="flex items-center justify-between gap-2">
        <button
          type="button"
          onClick={() => setExpanded((prev) => !prev)}
          aria-expanded={expanded}
          className="flex min-w-0 flex-1 cursor-pointer items-center gap-2 text-left"
        >
          <CalendarCheck size={15} className="shrink-0 text-[var(--text-secondary)]" aria-hidden="true" />
          <h3 className="truncate font-heading text-xs font-bold text-[var(--text-primary)]">
            Radar de Vencimientos (30 días)
          </h3>
          <span className="hidden shrink-0 items-center gap-1.5 text-[11px] tabular-nums text-[var(--text-secondary)] sm:inline-flex">
            {loading ? (
              "Calculando..."
            ) : (
              <>
                <span className={overdueCount > 0 ? "font-semibold text-[var(--critical)]" : ""}>
                  {overdueCount} vencidos
                </span>
                <span>·</span>
                <span>{upcomingCount} próximos</span>
              </>
            )}
          </span>
        </button>

        <div className="flex shrink-0 items-center gap-1.5">
          <button
            type="button"
            aria-label="Exportar calendario (.ics)"
            onClick={(e) => {
              e.stopPropagation();
              void downloadRadarIcs(30);
            }}
            className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-[11px] font-medium whitespace-nowrap text-[var(--text-primary)] hover:bg-[var(--surface)]"
          >
            <DownloadSimple size={13} aria-hidden="true" />
            Exportar .ics
          </button>
          <button
            type="button"
            aria-label={expanded ? "Colapsar radar de vencimientos" : "Desplegar radar de vencimientos"}
            aria-expanded={expanded}
            onClick={() => setExpanded((prev) => !prev)}
            className="inline-flex h-6 w-6 cursor-pointer items-center justify-center rounded border border-[var(--border)] bg-[var(--bg)] text-[var(--text-secondary)] hover:bg-[var(--surface)] hover:text-[var(--text-primary)]"
          >
            <CaretDown
              size={13}
              aria-hidden="true"
              className={`transition-transform duration-150 ${expanded ? "rotate-180" : ""}`}
            />
          </button>
        </div>
      </div>

      {expanded && (
        <div className="mt-2.5 border-t border-[var(--border)] pt-2">
          {loading ? (
            <p className="py-3 text-center text-xs text-[var(--text-secondary)]">
              Calculando plazos...
            </p>
          ) : items.length === 0 ? (
            <p className="py-3 text-center text-xs text-[var(--text-secondary)]">
              Sin vencimientos próximos ni atrasados en los próximos 30 días.
            </p>
          ) : (
            <div className="max-h-[240px] divide-y divide-[var(--border)] overflow-y-auto">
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
                    className="flex w-full cursor-pointer items-center justify-between gap-2 py-1.5 text-left text-xs hover:bg-[var(--bg)]/60"
                  >
                    <div className="min-w-0 flex-1">
                      <span className="rounded border border-[var(--border)] bg-[var(--bg)] px-1.5 py-0.5 text-[10px] font-medium text-[var(--text-secondary)]">
                        {SOURCE_LABELS[item.source]}
                      </span>
                      <span className="ml-2 font-medium text-[var(--text-primary)]">
                        {item.title}
                      </span>
                    </div>
                    <div className="flex shrink-0 items-center gap-2">
                      <span className="font-mono text-[11px] tabular-nums text-[var(--text-secondary)]">
                        {item.due_date}
                      </span>
                      <span
                        className={`rounded border px-1.5 py-0.5 font-mono text-[10px] font-semibold tabular-nums ${cls}`}
                      >
                        {dayText}
                      </span>
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
