import { CheckCircle, Info, Warning, X } from "@phosphor-icons/react";

export type ToastTone = "ok" | "info" | "critical";

export interface ToastItem {
  id: string;
  message: string;
  tone?: ToastTone;
  actionLabel?: string;
  onAction?: () => void;
}

interface ToastContainerProps {
  toasts: ToastItem[];
  onDismiss: (id: string) => void;
}

export function ToastContainer({ toasts, onDismiss }: ToastContainerProps) {
  if (toasts.length === 0) return null;

  return (
    <div
      aria-live="polite"
      className="fixed bottom-4 right-4 z-[60] flex w-full max-w-sm flex-col gap-2"
    >
      {toasts.map((toast) => {
        const tone = toast.tone ?? "ok";
        const Icon = tone === "critical" ? Warning : tone === "info" ? Info : CheckCircle;
        const borderClass =
          tone === "critical"
            ? "border-[var(--critical)]/50"
            : tone === "info"
              ? "border-[var(--accent)]/50"
              : "border-[var(--ok)]/50";
        const iconClass =
          tone === "critical"
            ? "text-[var(--critical)]"
            : tone === "info"
              ? "text-[var(--accent)]"
              : "text-[var(--ok)]";

        return (
          <div
            key={toast.id}
            role="status"
            className={`flex items-start gap-2.5 rounded border ${borderClass} bg-[var(--surface)] px-3.5 py-2.5 text-xs shadow-lg`}
          >
            <Icon size={16} weight="fill" className={`mt-0.5 shrink-0 ${iconClass}`} aria-hidden="true" />
            <div className="min-w-0 flex-1">
              <p className="font-medium text-[var(--text-primary)]">{toast.message}</p>
              {toast.actionLabel && toast.onAction && (
                <button
                  type="button"
                  onClick={() => {
                    toast.onAction?.();
                    onDismiss(toast.id);
                  }}
                  className="mt-1 cursor-pointer font-semibold text-[var(--accent)] hover:underline"
                >
                  {toast.actionLabel}
                </button>
              )}
            </div>
            <button
              type="button"
              onClick={() => onDismiss(toast.id)}
              aria-label="Cerrar notificación"
              className="cursor-pointer text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            >
              <X size={14} aria-hidden="true" />
            </button>
          </div>
        );
      })}
    </div>
  );
}
