import { useEffect, useState } from "react";
import { Check, Copy, DownloadSimple } from "@phosphor-icons/react";

const API_BASE = import.meta.env.DEV ? "http://127.0.0.1:8000" : "";

interface NotificationBlock {
  number: string;
  title: string;
  content: string;
}

interface NotificationBlocksPayload {
  incident_id: string;
  banner: string;
  aepd_72h: NotificationBlock[];
  incibe_nis2_24h: NotificationBlock[];
}

interface IncidentNotificationBlocksSectionProps {
  incidentId: string;
}

export function IncidentNotificationBlocksSection({
  incidentId,
}: IncidentNotificationBlocksSectionProps) {
  const [data, setData] = useState<NotificationBlocksPayload | null>(null);
  const [authority, setAuthority] = useState<"aepd" | "incibe">("aepd");
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  useEffect(() => {
    void fetch(
      `${API_BASE}/api/v1/incidents/tickets/${encodeURIComponent(incidentId)}/notification-blocks?format=json&preview=true`,
    )
      .then((res) => (res.ok ? res.json() : null))
      .then((json: { data: NotificationBlocksPayload } | null) => setData(json?.data ?? null))
      .catch(() => setData(null));
  }, [incidentId]);

  const copyBlock = async (key: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      // Clipboard API fallback omitted in non-secure environments
    }
    setCopiedKey(key);
    window.setTimeout(() => setCopiedKey(null), 1500);
  };

  const downloadPdf = async () => {
    const res = await fetch(
      `${API_BASE}/api/v1/incidents/tickets/${encodeURIComponent(incidentId)}/notification-blocks?format=pdf`,
    );
    if (!res.ok) return;
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `notificacion_${incidentId}.pdf`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  };

  if (!data) {
    return <p className="text-xs text-[var(--text-secondary)]">Cargando bloques de notificación...</p>;
  }

  const blocks = authority === "aepd" ? data.aepd_72h : data.incibe_nis2_24h;

  return (
    <div className="space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="inline-flex rounded border border-[var(--border)] bg-[var(--bg)] p-0.5">
          <button
            type="button"
            onClick={() => setAuthority("aepd")}
            className={`cursor-pointer rounded px-2.5 py-1 text-[11px] font-medium ${
              authority === "aepd"
                ? "bg-[var(--surface)] text-[var(--text-primary)]"
                : "text-[var(--text-secondary)]"
            }`}
          >
            Sede AEPD 72h ({data.aepd_72h.length})
          </button>
          <button
            type="button"
            onClick={() => setAuthority("incibe")}
            className={`cursor-pointer rounded px-2.5 py-1 text-[11px] font-medium ${
              authority === "incibe"
                ? "bg-[var(--surface)] text-[var(--text-primary)]"
                : "text-[var(--text-secondary)]"
            }`}
          >
            INCIBE / NIS2 24h ({data.incibe_nis2_24h.length})
          </button>
        </div>
        <button
          type="button"
          onClick={() => void downloadPdf()}
          className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-2.5 py-1 text-[11px] text-[var(--surface)]"
        >
          <DownloadSimple size={12} aria-hidden="true" />
          Descargar PDF
        </button>
      </div>

      <p className="rounded border border-[var(--warning)]/30 bg-[var(--warning)]/10 px-2.5 py-1.5 text-[11px] text-[var(--warning)]">
        {data.banner}
      </p>

      <div className="space-y-2">
        {blocks.map((blk) => {
          const key = `${authority}-${blk.number}`;
          return (
            <div key={key} className="rounded border border-[var(--border)] bg-[var(--bg)] p-3">
              <div className="flex items-center justify-between gap-2">
                <p className="font-semibold text-[var(--text-primary)]">
                  {blk.number}. {blk.title}
                </p>
                <button
                  type="button"
                  onClick={() => void copyBlock(key, blk.content)}
                  className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--surface)] px-2 py-0.5 text-[11px]"
                >
                  {copiedKey === key ? <Check size={11} aria-hidden="true" /> : <Copy size={11} aria-hidden="true" />}
                  {copiedKey === key ? "Copiado" : "Copiar bloque"}
                </button>
              </div>
              <p className="mt-1 text-[11px] text-[var(--text-secondary)]">{blk.content}</p>
            </div>
          );
        })}
      </div>
    </div>
  );
}
