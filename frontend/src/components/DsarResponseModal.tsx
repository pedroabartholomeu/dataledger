import { useEffect, useState } from "react";
import { Check, Copy, DownloadSimple, X } from "@phosphor-icons/react";

import {
  downloadDsarResponseTemplate,
  fetchDsarResponseTemplate,
} from "../api/productivityClient";
import type {
  DSARResponseDocument,
  DSARResponseTemplateType,
} from "../types/productivity";

interface DsarResponseModalProps {
  requestId: string | null;
  onClose: () => void;
  onCopied: (message: string) => void;
}

const TEMPLATE_OPTIONS: { id: DSARResponseTemplateType; label: string }[] = [
  { id: "ack", label: "Acuse de recibo (1 mes)" },
  { id: "grant", label: "Estimación" },
  { id: "extension_2m", label: "Prórroga (+2 meses)" },
  { id: "partial_denial_block_art32", label: "Bloqueo Art. 32 LOPDGDD" },
];

export function DsarResponseModal({
  requestId,
  onClose,
  onCopied,
}: DsarResponseModalProps) {
  const [template, setTemplate] = useState<DSARResponseTemplateType>("ack");
  const [doc, setDoc] = useState<DSARResponseDocument | null>(null);
  const [loading, setLoading] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!requestId) return;
    setLoading(true);
    setError(null);
    fetchDsarResponseTemplate(requestId, template)
      .then(setDoc)
      .catch((err) => setError(err instanceof Error ? err.message : "No se pudo generar la plantilla."))
      .finally(() => setLoading(false));
  }, [requestId, template]);

  if (!requestId) return null;

  const handleCopy = async () => {
    if (!doc) return;
    try {
      await navigator.clipboard.writeText(doc.body_text);
      setCopied(true);
      onCopied(`Respuesta ${doc.template} de ${requestId} copiada al portapapeles.`);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      onCopied("No se pudo acceder al portapapeles.");
    }
  };

  return (
    <div className="fixed inset-0 z-[70] flex items-center justify-center bg-black/45 p-4" onClick={onClose}>
      <div
        role="dialog"
        aria-modal="true"
        aria-label={`Generar respuesta DSAR ${requestId}`}
        className="w-full max-w-2xl rounded-lg border border-[var(--border)] bg-[var(--surface)] p-5 shadow-xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-[var(--border)] pb-3">
          <div>
            <h3 className="font-heading text-sm font-bold text-[var(--text-primary)]">
              Generar respuesta determinista — {requestId}
            </h3>
            <p className="text-[11px] text-[var(--text-secondary)]">
              Borrador jurídico 100 % determinista. Sujeto a revisión humana y firma del DPO.
            </p>
          </div>
          <button type="button" onClick={onClose} aria-label="Cerrar" className="cursor-pointer">
            <X size={16} />
          </button>
        </div>

        <div className="mt-3 flex flex-wrap gap-1.5">
          {TEMPLATE_OPTIONS.map((opt) => (
            <button
              key={opt.id}
              type="button"
              onClick={() => setTemplate(opt.id)}
              className={`cursor-pointer rounded border px-2.5 py-1 text-xs font-medium ${
                template === opt.id
                  ? "border-[var(--text-primary)] bg-[var(--text-primary)] text-[var(--surface)]"
                  : "border-[var(--border)] bg-[var(--bg)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>

        {error && <p className="mt-2 text-xs text-[var(--critical)]">{error}</p>}

        <pre className="mt-3 max-h-[45vh] overflow-auto whitespace-pre-wrap rounded border border-[var(--border)] bg-[var(--bg)] p-3 font-mono text-[11px] leading-relaxed text-[var(--text-primary)]">
          {loading ? "Generando borrador..." : doc?.body_text ?? ""}
        </pre>

        <div className="mt-4 flex flex-wrap items-center justify-end gap-2">
          <button
            type="button"
            disabled={!doc}
            onClick={() => void handleCopy()}
            className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs font-medium text-[var(--text-primary)]"
          >
            {copied ? <Check size={13} className="text-[var(--ok)]" /> : <Copy size={13} />}
            {copied ? "Copiado" : "Copiar texto"}
          </button>
          <button
            type="button"
            disabled={!doc}
            onClick={() => void downloadDsarResponseTemplate(requestId, template, "markdown")}
            className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs font-medium text-[var(--text-primary)]"
          >
            <DownloadSimple size={13} />
            Markdown
          </button>
          <button
            type="button"
            disabled={!doc}
            onClick={() => void downloadDsarResponseTemplate(requestId, template, "pdf")}
            className="inline-flex cursor-pointer items-center gap-1 rounded bg-[var(--text-primary)] px-2.5 py-1.5 text-xs font-medium text-[var(--surface)]"
          >
            <DownloadSimple size={13} />
            PDF
          </button>
        </div>
      </div>
    </div>
  );
}
