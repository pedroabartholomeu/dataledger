import { useEffect, useMemo, useRef, useState } from "react";
import { ArrowRight, MagnifyingGlass, X } from "@phosphor-icons/react";

import { NAV_SECTIONS, type AppViewId } from "../utils/navigation";

export interface PaletteRecordItem {
  id: string;
  label: string;
  meta: string;
  view: AppViewId;
}

export interface PaletteActionItem {
  id: string;
  label: string;
  shortcut?: string;
  onRun: () => void;
}

interface CommandPaletteProps {
  open: boolean;
  records: PaletteRecordItem[];
  actions: PaletteActionItem[];
  onClose: () => void;
  onNavigate: (view: AppViewId) => void;
}

export function CommandPalette({
  open,
  records,
  actions,
  onClose,
  onNavigate,
}: CommandPaletteProps) {
  const [query, setQuery] = useState("");
  const inputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (open) {
      setQuery("");
      setTimeout(() => inputRef.current?.focus(), 0);
    }
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  const q = query.trim().toLowerCase();

  const navItems = useMemo(() => {
    const all = NAV_SECTIONS.flatMap((s) => s.items);
    if (!q) return all;
    return all.filter(
      (i) =>
        i.label.toLowerCase().includes(q) ||
        i.sectionLabel.toLowerCase().includes(q) ||
        i.id.toLowerCase().includes(q)
    );
  }, [q]);

  const matchedActions = useMemo(() => {
    if (!q) return actions;
    return actions.filter((a) => a.label.toLowerCase().includes(q));
  }, [actions, q]);

  const matchedRecords = useMemo(() => {
    if (!q) return records.slice(0, 8);
    return records
      .filter((r) => r.id.toLowerCase().includes(q) || r.label.toLowerCase().includes(q))
      .slice(0, 12);
  }, [records, q]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-[70] flex items-start justify-center bg-black/45 p-4 pt-20"
      onClick={onClose}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Paleta de comandos rápida"
        className="w-full max-w-xl overflow-hidden rounded-lg border border-[var(--border)] bg-[var(--surface)] shadow-xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-2 border-b border-[var(--border)] px-3.5 py-2.5">
          <MagnifyingGlass size={16} className="shrink-0 text-[var(--text-secondary)]" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Ir a módulo, buscar RAT-001 / VND-003 o ejecutar acción..."
            className="w-full bg-transparent text-xs text-[var(--text-primary)] outline-none placeholder:text-[var(--text-secondary)]"
          />
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar paleta"
            className="cursor-pointer rounded p-0.5 text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
          >
            <X size={15} />
          </button>
        </div>

        <div className="max-h-[60vh] overflow-y-auto p-2 text-xs">
          {matchedActions.length > 0 && (
            <div className="mb-2">
              <p className="px-2 py-1 text-[10px] font-semibold uppercase tracking-wider text-[var(--text-secondary)]">
                Acciones rápidas
              </p>
              {matchedActions.map((act) => (
                <button
                  key={act.id}
                  type="button"
                  onClick={() => {
                    onClose();
                    act.onRun();
                  }}
                  className="flex w-full cursor-pointer items-center justify-between rounded px-2.5 py-1.5 text-left text-[var(--text-primary)] hover:bg-[var(--bg)]"
                >
                  <span className="font-medium">{act.label}</span>
                  {act.shortcut && (
                    <span className="rounded border border-[var(--border)] px-1.5 py-0.5 font-mono text-[10px] text-[var(--text-secondary)]">
                      {act.shortcut}
                    </span>
                  )}
                </button>
              ))}
            </div>
          )}

          {navItems.length > 0 && (
            <div className="mb-2">
              <p className="px-2 py-1 text-[10px] font-semibold uppercase tracking-wider text-[var(--text-secondary)]">
                Módulos
              </p>
              {navItems.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => {
                    onNavigate(item.id);
                    onClose();
                  }}
                  className="flex w-full cursor-pointer items-center justify-between rounded px-2.5 py-1.5 text-left text-[var(--text-primary)] hover:bg-[var(--bg)]"
                >
                  <span>
                    <span className="font-medium">{item.label}</span>
                    <span className="ml-2 text-[11px] text-[var(--text-secondary)]">
                      {item.sectionLabel}
                    </span>
                  </span>
                  <ArrowRight size={13} className="text-[var(--text-secondary)]" />
                </button>
              ))}
            </div>
          )}

          {matchedRecords.length > 0 && (
            <div>
              <p className="px-2 py-1 text-[10px] font-semibold uppercase tracking-wider text-[var(--text-secondary)]">
                Registros
              </p>
              {matchedRecords.map((rec) => (
                <button
                  key={`${rec.view}-${rec.id}`}
                  type="button"
                  onClick={() => {
                    onNavigate(rec.view);
                    onClose();
                  }}
                  className="flex w-full cursor-pointer items-center justify-between gap-2 rounded px-2.5 py-1.5 text-left hover:bg-[var(--bg)]"
                >
                  <span className="min-w-0 truncate">
                    <span className="font-mono text-[11px] font-semibold text-[var(--text-secondary)]">
                      {rec.id}
                    </span>
                    <span className="ml-2 font-medium text-[var(--text-primary)]">{rec.label}</span>
                  </span>
                  <span className="shrink-0 text-[10px] text-[var(--text-secondary)]">{rec.meta}</span>
                </button>
              ))}
            </div>
          )}

          {matchedActions.length === 0 && navItems.length === 0 && matchedRecords.length === 0 && (
            <p className="px-3 py-6 text-center text-[var(--text-secondary)]">
              Sin resultados para "{query}".
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
