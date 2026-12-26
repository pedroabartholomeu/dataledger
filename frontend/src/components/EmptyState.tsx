import type { ReactNode } from "react";
import { Plus } from "@phosphor-icons/react";

interface EmptyStateProps {
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
  icon?: ReactNode;
}

export function EmptyState({
  title,
  description,
  actionLabel,
  onAction,
  icon,
}: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center rounded border border-dashed border-[var(--border)] bg-[var(--surface)] px-6 py-10 text-center">
      {icon && <div className="mb-2.5 text-[var(--text-secondary)]">{icon}</div>}
      <h3 className="font-heading text-sm font-bold text-[var(--text-primary)]">{title}</h3>
      <p className="mt-1 max-w-md text-xs text-[var(--text-secondary)]">{description}</p>
      {actionLabel && onAction && (
        <button
          type="button"
          onClick={onAction}
          className="mt-4 inline-flex cursor-pointer items-center gap-1.5 rounded bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)] hover:opacity-90"
        >
          <Plus size={13} weight="bold" aria-hidden="true" />
          {actionLabel}
        </button>
      )}
    </div>
  );
}
