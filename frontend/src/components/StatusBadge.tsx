import type { ReactNode } from "react";

export type BadgeTone = "ok" | "warning" | "critical" | "accent" | "neutral";

interface StatusBadgeProps {
  tone?: BadgeTone;
  children: ReactNode;
  className?: string;
}

const TONE_STYLES: Record<BadgeTone, string> = {
  ok: "border-[var(--ok)]/30 bg-[var(--ok)]/10 text-[var(--ok)]",
  warning: "border-[var(--warning)]/30 bg-[var(--warning)]/10 text-[var(--warning)]",
  critical: "border-[var(--critical)]/30 bg-[var(--critical)]/10 text-[var(--critical)]",
  accent: "border-[var(--accent)]/30 bg-[var(--accent)]/10 text-[var(--accent)]",
  neutral: "border-[var(--border)] bg-[var(--bg)] text-[var(--text-secondary)]",
};

export function StatusBadge({ tone = "neutral", children, className = "" }: StatusBadgeProps) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded border px-2 py-0.5 text-xs font-medium whitespace-nowrap ${TONE_STYLES[tone]} ${className}`}
    >
      {children}
    </span>
  );
}
