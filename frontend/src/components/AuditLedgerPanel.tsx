import { useState } from "react";
import { Check, Copy, DownloadSimple, ShieldCheck, WarningCircle } from "@phosphor-icons/react";

import { downloadLedgerExport } from "../api/ledgerClient";
import type { LedgerEvent, LedgerVerificationResult } from "../types/ledger";
import { StatusBadge } from "./StatusBadge";

interface AuditLedgerPanelProps {
  events: LedgerEvent[];
  total: number;
  verification: LedgerVerificationResult | null;
  loading: boolean;
  verifying: boolean;
  moduleFilter: string;
  query: string;
  onModuleFilterChange: (value: string) => void;
  onQueryChange: (value: string) => void;
  onVerify: () => Promise<void>;
}

export function AuditLedgerPanel({
  events,
  total,
  verification,
  loading,
  verifying,
  moduleFilter,
  query,
  onModuleFilterChange,
  onQueryChange,
  onVerify,
}: AuditLedgerPanelProps) {
  const [copied, setCopied] = useState(false);
  const [exporting, setExporting] = useState<string | null>(null);

  const headHash = verification?.head_hash ?? "GENESIS";
  const status = verification?.status ?? "empty";

  const copyHeadHash = async () => {
    try {
      await navigator.clipboard.writeText(headHash);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      // Clipboard API may be unavailable in non-secure contexts
    }
  };

  const handleExport = async (format: "json" | "pdf") => {
    setExporting(format);
    try {
      await downloadLedgerExport(format);
    } finally {
      setExporting(null);
    }
  };

  return (
    <div className="space-y-4">
      <section className="rounded border border-[var(--border)] bg-[var(--surface)] p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-start gap-2.5">
            {status === "tampered" ? (
              <WarningCircle size={20} className="mt-0.5 text-[var(--critical)]" aria-hidden="true" />
            ) : (
              <ShieldCheck
                size={20}
                className={`mt-0.5 ${status === "valid" ? "text-[var(--ok)]" : "text-[var(--text-secondary)]"}`}
                aria-hidden="true"
              />
            )}
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="font-heading text-sm font-bold text-[var(--text-primary)]">
                  Cadena Criptográfica SHA-256 (Art. 5.2 RGPD)
                </h2>
                <StatusBadge
                  tone={status === "valid" ? "ok" : status === "tampered" ? "critical" : "neutral"}
                >
                  {status === "valid"
                    ? "Cadena íntegra"
                    : status === "tampered"
                      ? `Alterada en seq #${verification?.first_broken_seq_id ?? "?"}`
                      : "Sin eventos"}
                </StatusBadge>
              </div>
              <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-[var(--text-secondary)]">
                <span className="tabular-nums">Total: {total} eventos</span>
                <span>|</span>
                <span className="font-mono text-[11px]">
                  head_hash: {headHash.length > 20 ? `${headHash.slice(0, 20)}...` : headHash}
                </span>
                <button
                  type="button"
                  onClick={() => void copyHeadHash()}
                  title="Copiar head_hash completo"
                  className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-1.5 py-0.5 text-[10px] font-medium text-[var(--text-primary)] hover:bg-[var(--surface)]"
                >
                  {copied ? <Check size={11} aria-hidden="true" /> : <Copy size={11} aria-hidden="true" />}
                  {copied ? "Copiado" : "Copiar"}
                </button>
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              disabled={verifying}
              onClick={() => void onVerify()}
              className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
            >
              <ShieldCheck size={14} aria-hidden="true" />
              {verifying ? "Verificando..." : "Verificar integridad de la cadena"}
            </button>
            <button
              type="button"
              disabled={exporting !== null}
              onClick={() => void handleExport("pdf")}
              className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--surface)] disabled:opacity-50"
            >
              <DownloadSimple size={13} aria-hidden="true" />
              PDF
            </button>
            <button
              type="button"
              disabled={exporting !== null}
              onClick={() => void handleExport("json")}
              className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--surface)] disabled:opacity-50"
            >
              <DownloadSimple size={13} aria-hidden="true" />
              JSON
            </button>
          </div>
        </div>
      </section>

      <section className="rounded border border-[var(--border)] bg-[var(--surface)]">
        <div className="flex flex-wrap items-center gap-2 border-b border-[var(--border)] p-3 text-xs">
          <input
            type="search"
            value={query}
            onChange={(e) => onQueryChange(e.target.value)}
            placeholder="Buscar acción, entidad o actor..."
            className="w-56 rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1 text-xs text-[var(--text-primary)]"
          />
          <select
            aria-label="Filtrar eventos por módulo"
            value={moduleFilter}
            onChange={(e) => onModuleFilterChange(e.target.value)}
            className="rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-xs text-[var(--text-primary)]"
          >
            <option value="">Todos los módulos</option>
            <option value="rat">RAT</option>
            <option value="dpia">EIPD</option>
            <option value="lia">LIA</option>
            <option value="toms">TOMs</option>
            <option value="ai_act">EU AI Act</option>
            <option value="vendors">Proveedores</option>
            <option value="tia">TIA</option>
            <option value="nis2">NIS2</option>
            <option value="incidents">Incidentes</option>
            <option value="dsar">DSAR</option>
            <option value="capa">CAPA</option>
            <option value="retention">Retención</option>
            <option value="docgen">DocGen</option>
            <option value="training">Formación</option>
            <option value="workspace">Workspace</option>
            <option value="dossier">Dossier</option>
          </select>
        </div>

        <div className="max-h-[65vh] overflow-auto">
          <table className="w-full text-left text-xs">
            <thead className="sticky top-0 z-10 border-b border-[var(--border)] bg-[var(--bg)] text-[11px] uppercase tracking-wider text-[var(--text-secondary)]">
              <tr>
                <th className="px-3 py-2 font-semibold">Seq</th>
                <th className="px-3 py-2 font-semibold">Fecha UTC</th>
                <th className="px-3 py-2 font-semibold">Módulo</th>
                <th className="px-3 py-2 font-semibold">Acción</th>
                <th className="px-3 py-2 font-semibold">Entidad</th>
                <th className="px-3 py-2 font-semibold">Actor</th>
                <th className="px-3 py-2 font-semibold">Encadenado SHA-256</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border)]">
              {loading ? (
                <tr>
                  <td colSpan={7} className="px-3 py-6 text-center text-[var(--text-secondary)]">
                    Cargando registros del Libro Mayor...
                  </td>
                </tr>
              ) : events.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-3 py-6 text-center text-[var(--text-secondary)]">
                    No hay eventos sellados en este workspace.
                  </td>
                </tr>
              ) : (
                events.map((ev) => (
                  <tr key={ev.event_id} className="hover:bg-[var(--bg)]/60">
                    <td className="whitespace-nowrap px-3 py-2 font-mono font-semibold tabular-nums text-[var(--text-primary)]">
                      #{ev.seq_id}
                    </td>
                    <td className="whitespace-nowrap px-3 py-2 font-mono tabular-nums text-[var(--text-secondary)]">
                      {ev.occurred_at_utc.slice(0, 19).replace("T", " ")}
                    </td>
                    <td className="whitespace-nowrap px-3 py-2">
                      <StatusBadge tone="neutral">{ev.module}</StatusBadge>
                    </td>
                    <td className="whitespace-nowrap px-3 py-2 font-mono text-[11px] text-[var(--text-primary)]">
                      {ev.action}
                    </td>
                    <td className="whitespace-nowrap px-3 py-2 font-mono text-[11px] text-[var(--text-primary)]">
                      {ev.entity_id}
                    </td>
                    <td className="whitespace-nowrap px-3 py-2 text-[var(--text-secondary)]">
                      {ev.actor}
                    </td>
                    <td className="whitespace-nowrap px-3 py-2 font-mono text-[11px] text-[var(--text-secondary)]">
                      {ev.prev_hash.slice(0, 10)} → {ev.event_hash.slice(0, 10)}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
