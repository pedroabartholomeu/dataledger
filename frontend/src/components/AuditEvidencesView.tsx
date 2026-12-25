import { useRef, useState, type ChangeEvent } from "react";
import { Archive, Database, DownloadSimple, FilePdf, UploadSimple } from "@phosphor-icons/react";

import { downloadAnalyticsExport } from "../api/dsarClient";
import { downloadRatExport } from "../api/ratClient";
import { downloadVendorsExport } from "../api/vendorsClient";
import type { WorkspaceInfo } from "../types/workspaces";
import { StatusBadge } from "./StatusBadge";

interface AuditEvidencesViewProps {
  activeWorkspace: string;
  workspaceInfo: WorkspaceInfo | null;
  onDownloadBackup: (name: string) => Promise<void>;
  onRestoreBackup: (name: string, file: File) => Promise<void>;
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} B`;
  }
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(0)} KB`;
  }
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function AuditEvidencesView({
  activeWorkspace,
  workspaceInfo,
  onDownloadBackup,
  onRestoreBackup,
}: AuditEvidencesViewProps) {
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const runAction = async (key: string, fn: () => Promise<void>) => {
    setBusy(key);
    setError(null);
    try {
      await fn();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo completar la operación.");
    } finally {
      setBusy(null);
    }
  };

  const handleRestore = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) {
      return;
    }
    await runAction("restore", () => onRestoreBackup(activeWorkspace, file));
  };

  return (
    <div className="space-y-5">
      <section className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="rounded border border-[var(--border)] bg-[var(--surface)] p-4">
          <div className="flex items-center justify-between gap-2 border-b border-[var(--border)] pb-3">
            <div className="flex items-center gap-2">
              <Database size={16} className="text-[var(--text-secondary)]" aria-hidden="true" />
              <h2 className="font-heading text-sm font-bold text-[var(--text-primary)]">
                Backup y Restauración SQLite
              </h2>
            </div>
            <StatusBadge tone="neutral">{activeWorkspace}</StatusBadge>
          </div>
          <dl className="mt-3 grid grid-cols-2 gap-3 text-xs">
            <div>
              <dt className="text-[var(--text-secondary)]">Tamaño base local</dt>
              <dd className="mt-0.5 font-mono font-medium tabular-nums text-[var(--text-primary)]">
                {workspaceInfo ? formatBytes(workspaceInfo.size_bytes) : "—"}
              </dd>
            </div>
            <div>
              <dt className="text-[var(--text-secondary)]">Última modificación</dt>
              <dd className="mt-0.5 font-mono font-medium tabular-nums text-[var(--text-primary)]">
                {workspaceInfo ? workspaceInfo.updated_at_utc.slice(0, 19).replace("T", " ") : "—"}
              </dd>
            </div>
          </dl>
          <div className="mt-4 flex flex-wrap gap-2">
            <button
              type="button"
              disabled={busy !== null}
              onClick={() => void runAction("backup", () => onDownloadBackup(activeWorkspace))}
              className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
            >
              <DownloadSimple size={14} aria-hidden="true" />
              {busy === "backup" ? "Generando..." : "Descargar backup .db"}
            </button>
            <button
              type="button"
              disabled={busy !== null}
              onClick={() => fileInputRef.current?.click()}
              className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--border)] bg-[var(--bg)] px-3 py-1.5 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--surface)] disabled:opacity-50"
            >
              <UploadSimple size={14} aria-hidden="true" />
              {busy === "restore" ? "Restaurando..." : "Restaurar backup .db"}
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept=".db,.sqlite,.sqlite3"
              className="hidden"
              onChange={(e) => void handleRestore(e)}
            />
          </div>
          {error && <p className="mt-2 text-xs text-[var(--critical)]">{error}</p>}
        </div>

        <div className="rounded border border-[var(--border)] bg-[var(--surface)] p-4">
          <div className="flex items-center gap-2 border-b border-[var(--border)] pb-3">
            <FilePdf size={16} className="text-[var(--text-secondary)]" aria-hidden="true" />
            <h2 className="font-heading text-sm font-bold text-[var(--text-primary)]">
              Exportaciones Ejecutivas PDF
            </h2>
          </div>
          <p className="mt-2 text-xs text-[var(--text-secondary)]">
            Informes A4 firmados con huella SHA-256, numeración Página X de Y y aviso de supervisión humana.
          </p>
          <div className="mt-4 flex flex-col gap-2">
            <button
              type="button"
              disabled={busy !== null}
              onClick={() => void runAction("pdf-exec", () => downloadAnalyticsExport("pdf"))}
              className="flex cursor-pointer items-center justify-between rounded border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--surface)] disabled:opacity-50"
            >
              <span>Informe Ejecutivo Dirección (5 pilares)</span>
              <DownloadSimple size={14} aria-hidden="true" />
            </button>
            <button
              type="button"
              disabled={busy !== null}
              onClick={() => void runAction("pdf-rat", () => downloadRatExport("pdf"))}
              className="flex cursor-pointer items-center justify-between rounded border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--surface)] disabled:opacity-50"
            >
              <span>RAT Oficial Art. 30/32 + EIPD + EU AI Act</span>
              <DownloadSimple size={14} aria-hidden="true" />
            </button>
            <button
              type="button"
              disabled={busy !== null}
              onClick={() => void runAction("pdf-vnd", () => downloadVendorsExport("pdf"))}
              className="flex cursor-pointer items-center justify-between rounded border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--surface)] disabled:opacity-50"
            >
              <span>Registro de Encargados Art. 28 + TIA</span>
              <DownloadSimple size={14} aria-hidden="true" />
            </button>
          </div>
        </div>
      </section>

      <section className="rounded border border-[var(--border)] bg-[var(--surface)] p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Archive size={16} className="text-[var(--text-secondary)]" aria-hidden="true" />
            <h3 className="font-heading text-sm font-bold text-[var(--text-primary)]">
              Espacio reservado — Libro Mayor SHA-256 y Dossier AEPD
            </h3>
          </div>
          <StatusBadge tone="neutral">Próxima release v6.2.0</StatusBadge>
        </div>
        <p className="mt-2 text-xs text-[var(--text-secondary)]">
          Esta sección alojará el registro inmutable encadenado por hash SHA-256 de todas las decisiones DPO y el generador de Dossier de Inspección AEPD sin alterar la navegación actual.
        </p>
      </section>
    </div>
  );
}
