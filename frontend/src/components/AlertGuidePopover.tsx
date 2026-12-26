import { useEffect, useState } from "react";
import { Question, X } from "@phosphor-icons/react";

import { ALERT_GUIDES, type AlertGuideId } from "../data/alertGuides";
import { LegalArticleTag } from "./LegalArticleTag";

interface AlertGuidePopoverProps {
  guideId: AlertGuideId;
}

export function AlertGuidePopover({ guideId }: AlertGuidePopoverProps) {
  const [open, setOpen] = useState(false);
  const guide = ALERT_GUIDES[guideId];

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  return (
    <span className="inline-flex align-middle">
      <button
        type="button"
        onClick={(e) => {
          e.stopPropagation();
          setOpen(true);
        }}
        aria-label={`Cómo arreglar: ${guide.title}`}
        className="inline-flex h-4 w-4 cursor-pointer items-center justify-center rounded-full border border-[var(--border)] bg-[var(--bg)] text-[var(--text-secondary)] hover:border-[var(--text-primary)] hover:text-[var(--text-primary)]"
      >
        <Question size={11} weight="bold" aria-hidden="true" />
      </button>

      {open && (
        <div
          className="fixed inset-0 z-[80] flex items-center justify-center bg-black/35 p-4"
          onClick={(e) => {
            e.stopPropagation();
            setOpen(false);
          }}
        >
          <div
            role="dialog"
            aria-modal="true"
            aria-label={guide.title}
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-sm rounded-lg border border-[var(--border)] bg-[var(--surface)] p-4 text-left text-xs shadow-xl"
          >
            <div className="flex items-start justify-between gap-2">
              <div>
                <p className="font-heading text-xs font-bold text-[var(--text-primary)]">
                  {guide.title}
                </p>
                <div className="mt-1">
                  <LegalArticleTag
                    framework={guide.framework}
                    reference={guide.reference}
                    label={`${guide.framework} ${guide.reference}`}
                  />
                </div>
              </div>
              <button
                type="button"
                onClick={() => setOpen(false)}
                aria-label="Cerrar guía"
                className="cursor-pointer rounded p-0.5 text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              >
                <X size={14} />
              </button>
            </div>
            <p className="mt-2.5 text-[11px] leading-relaxed text-[var(--text-secondary)]">
              {guide.legalSummary}
            </p>
            <ol className="mt-2.5 space-y-1.5 border-t border-[var(--border)] pt-2.5 text-[11px] text-[var(--text-primary)]">
              {guide.steps.map((step, idx) => (
                <li key={idx} className="flex gap-1.5">
                  <span className="font-mono font-semibold text-[var(--text-secondary)]">
                    {idx + 1}.
                  </span>
                  <span>{step}</span>
                </li>
              ))}
            </ol>
          </div>
        </div>
      )}
    </span>
  );
}
