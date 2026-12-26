import { useEffect, useRef, useState, type ChangeEvent } from "react";
import { Archive, CheckCircle, Database, DownloadSimple, FilePdf, ShieldCheck, UploadSimple, Warning } from "@phosphor-icons/react";

import { downloadAnalyticsExport } from "../api/dsarClient";
import { downloadAepdDossierZip, verifyLedgerChain } from "../api/ledgerClient";
import { fetchPreInspection } from "../api/productivityClient";
import { downloadRatExport } from "../api/ratClient";
import { downloadVendorsExport } from "../api/vendorsClient";
import type { LedgerVerificationResult } from "../types/ledger";
import type { PreInspectionStatus } from "../types/productivity";
import type { WorkspaceInfo } from "../types/workspaces";
import type { AppViewId } from "../utils/navigation";
import { AnnualReportAndDiffSection } from "./AnnualReportAndDiffSection";
import { StatusBadge } from "./StatusBadge";

const DOSSIER_CHECKLIST = [
  "01_Resumen_Ejecutivo/resumen_ejecutivo.pdf",
  "02_RAT_y_EIPD_AI_Act/rat_oficial.pdf + rat_datos.csv",
  "02_RAT_y_EIPD_AI_Act/riesgos_dpia_lia_toms.json",
  "03_Proveedores_y_TIA/proveedores_tia.pdf + proveedores.csv",
  "04_Planes_CAPA/planes_accion_capa.pdf + capa.csv",
  "05_Libro_Mayor_SHA256/audit_ledger.pdf + audit_ledger.json",
  "06_Retencion_y_Bloqueo/calendario_retencion.pdf + retencion.csv",
  "07_Formacion_Art39/formacion_concienciacion.pdf + formacion.csv",
  "08_Matriz_Multinormativa/crosswalk_multinormativo.pdf + crosswalk.csv",
  "08_Dictamenes_DPO/dictamenes_dpo.pdf + dictamenes_dpo.csv + DIC-*.pdf",
  "09_Boveda_Evidencias/inventario_evidencias.json + adjuntos SHA-256",
  "manifest.json (SHA-256 individual por archivo)",
];

interface AuditEvidencesViewProps {
  activeWorkspace: string;
  workspaceInfo: WorkspaceInfo | null;
  onDownloadBackup: (name: string) => Promise<void>;
  onRestoreBackup: (name: string, file: File) => Promise<void>;
  onNavigate?: (view: AppViewId) => void;
  onNotify?: (message: string) => void;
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
  onNavigate,
  onNotify,
}: AuditEvidencesViewProps) {
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [chain, setChain] = useState<LedgerVerificationResult | null>(null);
  const [preInspection, setPreInspection] = useState<PreInspectionStatus | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    void verifyLedgerChain()
      .then(setChain)
      .catch(() => setChain(null));
    void fetchPreInspection()
      .then(setPreInspection)
      .catch(() => setPreInspection(null));
  }, [activeWorkspace]);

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
          <p className="mt-3 rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-2 text-[11px] text-[var(--text-secondary)]">
            El backup <span className="font-mono">.db</span> incluye todos los registros y huellas SHA-256. Los archivos adjuntos de la <strong>Bóveda de Evidencias</strong> residen en{" "}
            <span className="font-mono">data/workspaces/{activeWorkspace}/evidences/</span> y se empaquetan íntegros al exportar el <strong>Dossier AEPD (.zip)</strong>.
          </p>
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
        {preInspection && (
          <div className="mb-4 rounded border border-[var(--border)] bg-[var(--bg)] p-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-heading text-xs font-bold text-[var(--text-primary)]">
                Semáforo Pre-Inspección ({preInspection.passed_count}/{preInspection.total_checks})
              </span>
              <StatusBadge tone={preInspection.all_passed ? "ok" : "warning"}>
                {preInspection.all_passed ? "Listo para inspección" : "Revisar avisos"}
              </StatusBadge>
            </div>
            <ul className="mt-2 space-y-1.5 text-xs">
              {preInspection.checks.map((chk) => (
                <li key={chk.id} className="flex items-center justify-between gap-2">
                  <span className="flex items-center gap-1.5 text-[var(--text-primary)]">
                    {chk.passed ? (
                      <CheckCircle size={14} className="shrink-0 text-[var(--ok)]" aria-hidden="true" />
                    ) : (
                      <Warning size={14} className="shrink-0 text-[var(--critical)]" aria-hidden="true" />
                    )}
                    <span className={chk.passed ? "" : "font-medium"}>{chk.label}</span>
                  </span>
                  {onNavigate && (
                    <button
                      type="button"
                      onClick={() => onNavigate(chk.target_route as AppViewId)}
                      className="cursor-pointer text-[11px] font-semibold text-blue-700 hover:underline dark:text-blue-400"
                    >
                      Ir
                    </button>
                  )}
                </li>
              ))}
            </ul>
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--border)] pb-3">
          <div className="flex items-center gap-2">
            <Archive size={16} className="text-[var(--text-primary)]" aria-hidden="true" />
            <h3 className="font-heading text-sm font-bold text-[var(--text-primary)]">
              Dossier de Inspección AEPD (.zip firmado)
            </h3>
            {chain && (
              <StatusBadge
                tone={chain.status === "valid" ? "ok" : chain.status === "tampered" ? "critical" : "neutral"}
              >
                {chain.status === "valid"
                  ? `Cadena íntegra (${chain.total_events})`
                  : chain.status === "tampered"
                    ? `Alterada en #${chain.first_broken_seq_id ?? "?"}`
                    : "Sin eventos"}
              </StatusBadge>
            )}
          </div>
          <button
            type="button"
            disabled={busy !== null}
            onClick={() =>
              void runAction("dossier", async () => {
                await downloadAepdDossierZip();
                const updated = await verifyLedgerChain();
                setChain(updated);
              })
            }
            className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
          >
            <DownloadSimple size={14} aria-hidden="true" />
            {busy === "dossier" ? "Empaquetando..." : "Descargar Dossier AEPD (.zip)"}
          </button>
        </div>
        <p className="mt-2 text-xs text-[var(--text-secondary)]">
          Al exportar se sella primero el evento <span className="font-mono">dossier.exported</span> en el Libro Mayor SHA-256 y se genera un paquete ZIP con manifiesto verificable.
        </p>
        <ul className="mt-3 grid grid-cols-1 gap-1.5 text-xs sm:grid-cols-2">
          {DOSSIER_CHECKLIST.map((item) => (
            <li key={item} className="flex items-center gap-2 text-[var(--text-primary)]">
              <CheckCircle size={14} className="shrink-0 text-[var(--ok)]" aria-hidden="true" />
              <span className="font-mono text-[11px]">{item}</span>
            </li>
          ))}
        </ul>
        {chain && (
          <div className="mt-3 flex items-center gap-2 rounded border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-[11px] text-[var(--text-secondary)]">
            <ShieldCheck size={14} className="shrink-0" aria-hidden="true" />
            <span className="truncate font-mono">head_hash: {chain.head_hash}</span>
          </div>
        )}
      </section>

      <AnnualReportAndDiffSection
        activeWorkspace={activeWorkspace}
        onNotify={onNotify}
      />
    </div>
  );
}
