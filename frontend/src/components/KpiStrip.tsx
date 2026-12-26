import { CheckCircle, ClipboardText, ShieldWarning, UserCheck } from "@phosphor-icons/react";

import type { RatKpis } from "../utils/metrics";
import { AnimatedNumber } from "./AnimatedNumber";

interface KpiStripProps {
  kpis: RatKpis;
  loading: boolean;
}

export function KpiStrip({ kpis, loading }: KpiStripProps) {
  const cards = [
    {
      label: "Tratamientos RAT",
      value: String(kpis.totalActivities),
      detail: "Actividades Art. 30 registradas",
      icon: ClipboardText,
      toneClass: "text-[var(--text-primary)]",
    },
    {
      label: "Señales críticas",
      value: String(kpis.criticalFindings),
      detail: `${kpis.totalFindings} señales totales activas`,
      icon: ShieldWarning,
      toneClass: kpis.criticalFindings > 0 ? "text-[var(--critical)]" : "text-[var(--text-primary)]",
    },
    {
      label: "Conformes (0 señales)",
      value: String(kpis.compliantActivities),
      detail: "Sin brechas deterministas",
      icon: CheckCircle,
      toneClass: kpis.compliantActivities > 0 ? "text-[var(--ok)]" : "text-[var(--text-primary)]",
    },
    {
      label: "Validados por DPO",
      value: `${kpis.validatedByDpo} / ${kpis.totalActivities}`,
      detail: "Revisión humana registrada",
      icon: UserCheck,
      toneClass: "text-[var(--accent)]",
    },
  ];

  return (
    <section aria-label="Indicadores de cumplimiento" className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
      {cards.map((card) => {
        const Icon = card.icon;
        return (
          <div
            key={card.label}
            className="card-interactive rounded border border-[var(--border)] bg-[var(--surface)] px-4 py-3.5"
          >
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-medium text-[var(--text-secondary)]">{card.label}</span>
              <Icon size={16} className="text-[var(--text-secondary)]" aria-hidden="true" />
            </div>
            {loading ? (
              <div className="mt-2.5 space-y-2">
                <div className="h-7 w-16 animate-pulse rounded bg-[var(--border)]" />
                <div className="h-3.5 w-32 animate-pulse rounded bg-[var(--border)]/70" />
              </div>
            ) : (
              <>
                <p className={`mt-1.5 font-heading text-2xl font-bold tracking-tight tabular-nums ${card.toneClass}`}>
                  {/^\d+$/.test(card.value) ? (
                    <AnimatedNumber value={Number(card.value)} />
                  ) : (
                    card.value
                  )}
                </p>
                <p className="mt-0.5 text-xs text-[var(--text-secondary)] tabular-nums">{card.detail}</p>
              </>
            )}
          </div>
        );
      })}
    </section>
  );
}
