import { useEffect, useState } from "react";
import { Check, Copy, DownloadSimple } from "@phosphor-icons/react";

import {
  downloadDpaDraftPdf,
  fetchDpaDraft,
  fetchDpaDraftMarkdown,
  type DpaDraftData,
} from "../api/docgenClient";
import { StatusBadge } from "./StatusBadge";

interface VendorDpaDraftSectionProps {
  vendorId: string;
}

export function VendorDpaDraftSection({ vendorId }: VendorDpaDraftSectionProps) {
  const [data, setData] = useState<DpaDraftData | null>(null);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void fetchDpaDraft(vendorId, true)
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Error cargando borrador DPA."));
  }, [vendorId]);

  const handleCopyMd = async () => {
    const md = await fetchDpaDraftMarkdown(vendorId);
    try {
      await navigator.clipboard.writeText(md);
    } catch {
      // Clipboard API fallback omitted in non-secure environments
    }
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1500);
  };

  if (error) return <p className="text-xs text-[var(--critical)]">{error}</p>;
  if (!data) return <p className="text-xs text-[var(--text-secondary)]">Generando borrador DPA...</p>;

  return (
    <div className="space-y-4 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded border border-[var(--border)] bg-[var(--bg)] p-2.5">
        <StatusBadge tone="neutral">Sin IA · Determinista Art. 28.3</StatusBadge>
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => void handleCopyMd()}
            className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--surface)] px-2 py-1 text-[11px]"
          >
            {copied ? <Check size={12} aria-hidden="true" /> : <Copy size={12} aria-hidden="true" />}
            {copied ? "Copiado" : "Copiar Markdown"}
          </button>
          <button
            type="button"
            onClick={() => void downloadDpaDraftPdf(vendorId)}
            className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-2.5 py-1 text-[11px] text-[var(--surface)]"
          >
            <DownloadSimple size={12} aria-hidden="true" /> PDF
          </button>
        </div>
      </div>

      <p className="rounded border border-[var(--warning)]/30 bg-[var(--warning)]/10 px-2.5 py-1.5 text-[11px] text-[var(--warning)]">
        {data.banner}
      </p>

      <div className="space-y-2">
        {data.clauses.map((cl) => (
          <div key={cl.number} className="rounded border border-[var(--border)] bg-[var(--bg)] p-2.5">
            <p className="font-semibold text-[var(--text-primary)]">
              Cláusula {cl.number}. {cl.title}
            </p>
            <p className="mt-0.5 text-[11px] text-[var(--text-secondary)]">{cl.body}</p>
          </div>
        ))}
      </div>

      <section>
        <h3 className="mb-1.5 font-heading text-xs font-bold text-[var(--text-primary)]">
          Anexo I — Subencargados Autorizados ({data.annex_i_subprocessors.length})
        </h3>
        {data.annex_i_subprocessors.length === 0 ? (
          <p className="text-[11px] text-[var(--text-secondary)]">No hay subencargados declarados.</p>
        ) : (
          <table className="w-full border-collapse border border-[var(--border)] text-[11px]">
            <thead className="bg-[var(--bg)]">
              <tr>
                <th className="px-2.5 py-1.5 text-left">Nombre</th>
                <th className="px-2.5 py-1.5 text-left">País</th>
                <th className="px-2.5 py-1.5 text-left">Finalidad</th>
              </tr>
            </thead>
            <tbody>
              {data.annex_i_subprocessors.map((sp) => (
                <tr key={sp.name} className="border-t border-[var(--border)]">
                  <td className="px-2.5 py-1.5 font-medium text-[var(--text-primary)]">{sp.name}</td>
                  <td className="px-2.5 py-1.5 font-mono">{sp.country}</td>
                  <td className="px-2.5 py-1.5 text-[var(--text-secondary)]">{sp.purpose}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </div>
  );
}
