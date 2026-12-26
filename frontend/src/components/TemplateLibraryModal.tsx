import { useEffect, useState } from "react";
import { Plus, X } from "@phosphor-icons/react";

import {
  cloneRatTemplate,
  cloneVendorTemplate,
  fetchTemplates,
} from "../api/productivityClient";
import type { CatalogTemplateItem } from "../types/productivity";

interface TemplateLibraryModalProps {
  open: boolean;
  mode: "rat" | "vendor";
  onClose: () => void;
  onCloned: (summary: string) => void;
}

export function TemplateLibraryModal({
  open,
  mode,
  onClose,
  onCloned,
}: TemplateLibraryModalProps) {
  const [items, setItems] = useState<CatalogTemplateItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [cloningId, setCloningId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setLoading(true);
    setError(null);
    fetchTemplates()
      .then((cat) => setItems(mode === "rat" ? cat.rat_templates : cat.vendor_templates))
      .catch((err) => setError(err instanceof Error ? err.message : "No se pudieron cargar las plantillas."))
      .finally(() => setLoading(false));
  }, [open, mode]);

  if (!open) return null;

  const handleClone = async (templateId: string) => {
    setCloningId(templateId);
    setError(null);
    try {
      const created =
        mode === "rat"
          ? await cloneRatTemplate(templateId)
          : await cloneVendorTemplate(templateId);
      onCloned(`Creado desde plantilla: ${created.id} (${created.name}).`);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo clonar la plantilla.");
    } finally {
      setCloningId(null);
    }
  };

  return (
    <div className="fixed inset-0 z-[70] flex items-center justify-center bg-black/45 p-4" onClick={onClose}>
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Biblioteca de plantillas"
        className="w-full max-w-lg rounded-lg border border-[var(--border)] bg-[var(--surface)] p-5 shadow-xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-[var(--border)] pb-3">
          <h3 className="font-heading text-sm font-bold text-[var(--text-primary)]">
            {mode === "rat" ? "Plantillas RAT Vivo (1 clic)" : "Plantillas Proveedores Art. 28 (1 clic)"}
          </h3>
          <button type="button" onClick={onClose} aria-label="Cerrar" className="cursor-pointer">
            <X size={16} />
          </button>
        </div>

        {error && <p className="mt-2 text-xs text-[var(--critical)]">{error}</p>}

        <div className="mt-3 space-y-2">
          {loading ? (
            <p className="py-6 text-center text-xs text-[var(--text-secondary)]">Cargando catálogo local...</p>
          ) : (
            items.map((tpl) => (
              <div
                key={tpl.template_id}
                className="flex items-center justify-between gap-3 rounded border border-[var(--border)] bg-[var(--bg)] p-3 text-xs"
              >
                <div className="min-w-0">
                  <p className="font-semibold text-[var(--text-primary)]">
                    {tpl.title}{" "}
                    <span className="ml-1 text-[10px] font-normal text-[var(--text-secondary)]">
                      {tpl.category}
                    </span>
                  </p>
                  <p className="mt-0.5 text-[11px] text-[var(--text-secondary)]">{tpl.summary}</p>
                </div>
                <button
                  type="button"
                  disabled={cloningId !== null}
                  onClick={() => void handleClone(tpl.template_id)}
                  className="inline-flex shrink-0 cursor-pointer items-center gap-1 rounded bg-[var(--text-primary)] px-2.5 py-1 text-[11px] font-medium text-[var(--surface)] disabled:opacity-50"
                >
                  <Plus size={12} />
                  {cloningId === tpl.template_id ? "..." : "Usar"}
                </button>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
