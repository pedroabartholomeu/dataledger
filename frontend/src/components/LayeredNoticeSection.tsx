import { useEffect, useState } from "react";
import { Check, Copy, DownloadSimple } from "@phosphor-icons/react";

import {
  downloadLayeredNoticePdf,
  fetchLayeredNotice,
  fetchLayeredNoticeText,
  type LayeredNoticeData,
} from "../api/docgenClient";
import { StatusBadge } from "./StatusBadge";

interface LayeredNoticeSectionProps {
  activityId: string;
}

export function LayeredNoticeSection({ activityId }: LayeredNoticeSectionProps) {
  const [data, setData] = useState<LayeredNoticeData | null>(null);
  const [copied, setCopied] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void fetchLayeredNotice(activityId, true)
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Error cargando cláusula."));
  }, [activityId]);

  const copyFormat = async (format: "html" | "md") => {
    const text = await fetchLayeredNoticeText(activityId, format);
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      // Clipboard API fallback omitted in non-secure environments
    }
    setCopied(format);
    window.setTimeout(() => setCopied(null), 1500);
  };

  if (error) {
    return <p className="text-xs text-[var(--critical)]">{error}</p>;
  }
  if (!data) {
    return <p className="text-xs text-[var(--text-secondary)]">Generando vista previa determinista...</p>;
  }

  return (
    <div className="space-y-4 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded border border-[var(--border)] bg-[var(--bg)] p-2.5">
        <div className="flex flex-wrap items-center gap-1.5">
          <StatusBadge tone="neutral">Sin IA · Determinista</StatusBadge>
          {data.has_special_categories && <StatusBadge tone="warning">Art. 9.2</StatusBadge>}
          {data.has_international_transfers && <StatusBadge tone="warning">Transf. Intl.</StatusBadge>}
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={() => void copyFormat("html")}
            className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--surface)] px-2 py-1 text-[11px]"
          >
            {copied === "html" ? <Check size={12} aria-hidden="true" /> : <Copy size={12} aria-hidden="true" />}
            {copied === "html" ? "Copiado" : "Copiar HTML (1.ª capa)"}
          </button>
          <button
            type="button"
            onClick={() => void copyFormat("md")}
            className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--surface)] px-2 py-1 text-[11px]"
          >
            {copied === "md" ? <Check size={12} aria-hidden="true" /> : <Copy size={12} aria-hidden="true" />}
            {copied === "md" ? "Copiado" : "Copiar Markdown"}
          </button>
          <button
            type="button"
            onClick={() => void downloadLayeredNoticePdf(activityId)}
            className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-2.5 py-1 text-[11px] text-[var(--surface)]"
          >
            <DownloadSimple size={12} aria-hidden="true" /> PDF
          </button>
        </div>
      </div>

      <p className="rounded border border-[var(--warning)]/30 bg-[var(--warning)]/10 px-2.5 py-1.5 text-[11px] text-[var(--warning)]">
        {data.banner}
      </p>

      <section>
        <h3 className="mb-1.5 font-heading text-xs font-bold text-[var(--text-primary)]">
          1.ª Capa — Información básica (Art. 11.2 LOPDGDD)
        </h3>
        <table className="w-full border-collapse border border-[var(--border)] text-[11px]">
          <tbody>
            {data.layer_1.map((row) => (
              <tr key={row.field} className="border-b border-[var(--border)]">
                <th className="w-40 bg-[var(--bg)] px-2.5 py-1.5 text-left font-semibold text-[var(--text-primary)]">
                  {row.field}
                </th>
                <td className="px-2.5 py-1.5 text-[var(--text-secondary)]">{row.value}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="space-y-2">
        <h3 className="font-heading text-xs font-bold text-[var(--text-primary)]">
          2.ª Capa — Información detallada (Arts. 13/14 RGPD)
        </h3>
        {data.layer_2.map((sec) => (
          <div key={sec.section} className="rounded border border-[var(--border)] bg-[var(--bg)] p-2.5">
            <p className="font-semibold text-[var(--text-primary)]">{sec.section}</p>
            <p className="mt-0.5 text-[11px] text-[var(--text-secondary)]">{sec.content}</p>
          </div>
        ))}
      </section>
    </div>
  );
}
