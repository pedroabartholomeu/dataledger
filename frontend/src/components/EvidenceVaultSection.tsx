import { useCallback, useEffect, useRef, useState, type ChangeEvent } from "react";
import {
  CheckCircle,
  Copy,
  DownloadSimple,
  Paperclip,
  ShieldCheck,
  Trash,
  UploadSimple,
  Warning,
} from "@phosphor-icons/react";

import {
  deleteEvidence,
  downloadEvidenceFile,
  listEvidences,
  uploadEvidence,
  verifySingleEvidence,
} from "../api/evidencesClient";
import type {
  EvidenceEntityType,
  EvidenceIntegrityResult,
  EvidenceVaultItem,
} from "../types/evidences";
import { StatusBadge } from "./StatusBadge";

interface EvidenceVaultSectionProps {
  entityType: EvidenceEntityType;
  entityId: string;
  onNotify?: (message: string) => void;
}

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function EvidenceVaultSection({
  entityType,
  entityId,
  onNotify,
}: EvidenceVaultSectionProps) {
  const [items, setItems] = useState<EvidenceVaultItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notes, setNotes] = useState("");
  const [checks, setChecks] = useState<Record<string, EvidenceIntegrityResult>>({});
  const inputRef = useRef<HTMLInputElement | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await listEvidences(entityType, entityId);
      setItems(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudieron cargar las evidencias.");
    } finally {
      setLoading(false);
    }
  }, [entityType, entityId]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleFileChange = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      const created = await uploadEvidence(file, entityType, entityId, notes);
      setNotes("");
      setItems((prev) => [created, ...prev]);
      onNotify?.(`Evidencia ${created.evidence_id} sellada con SHA-256.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al subir la evidencia.");
    } finally {
      setUploading(false);
    }
  };

  const handleVerify = async (evidenceId: string) => {
    try {
      const res = await verifySingleEvidence(evidenceId);
      setChecks((prev) => ({ ...prev, [evidenceId]: res }));
      onNotify?.(
        res.status === "verified"
          ? `${evidenceId}: integridad SHA-256 verificada en disco.`
          : `${evidenceId}: alerta de integridad (${res.status}).`,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al verificar integridad.");
    }
  };

  const handleCopyHash = async (sha: string) => {
    try {
      await navigator.clipboard.writeText(sha);
      onNotify?.("Huella SHA-256 copiada al portapapeles.");
    } catch {
      onNotify?.("No se pudo copiar la huella SHA-256.");
    }
  };

  const handleDelete = async (evidenceId: string) => {
    try {
      await deleteEvidence(evidenceId);
      setItems((prev) => prev.filter((i) => i.evidence_id !== evidenceId));
      onNotify?.(`Evidencia ${evidenceId} eliminada y sellada en Libro Mayor.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al eliminar evidencia.");
    }
  };

  return (
    <section className="rounded border border-[var(--border)] bg-[var(--bg)] p-3">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border)] pb-2">
        <div className="flex items-center gap-1.5">
          <Paperclip size={14} className="text-[var(--text-secondary)]" aria-hidden="true" />
          <h4 className="font-heading text-xs font-bold uppercase tracking-wide text-[var(--text-primary)]">
            Evidencias adjuntas (SHA-256)
          </h4>
          <StatusBadge tone="neutral">{items.length}</StatusBadge>
        </div>
        <div className="flex items-center gap-1.5">
          <input
            type="text"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Nota opcional..."
            className="w-36 rounded border border-[var(--border)] bg-[var(--surface)] px-2 py-1 text-[11px] text-[var(--text-primary)]"
          />
          <button
            type="button"
            disabled={uploading}
            onClick={() => inputRef.current?.click()}
            className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-2.5 py-1 text-[11px] font-medium text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
          >
            <UploadSimple size={12} aria-hidden="true" />
            {uploading ? "Subiendo..." : "Adjuntar"}
          </button>
          <input
            ref={inputRef}
            type="file"
            accept=".pdf,.png,.jpg,.jpeg,.docx,.txt,.json"
            className="hidden"
            onChange={(e) => void handleFileChange(e)}
          />
        </div>
      </div>

      {error && <p className="mt-2 text-xs text-[var(--critical)]">{error}</p>}

      {loading ? (
        <p className="mt-2 text-xs text-[var(--text-secondary)]">Cargando evidencias...</p>
      ) : items.length === 0 ? (
        <p className="mt-2 text-xs text-[var(--text-secondary)]">
          Sin documentos adjuntos. Acepta PDF, PNG, JPG, DOCX, TXT o JSON (máx. 10 MB).
        </p>
      ) : (
        <ul className="mt-2 space-y-2">
          {items.map((item) => {
            const check = checks[item.evidence_id];
            return (
              <li
                key={item.evidence_id}
                className="flex flex-wrap items-center justify-between gap-2 rounded border border-[var(--border)] bg-[var(--surface)] px-2.5 py-2 text-xs"
              >
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="font-mono text-[11px] font-semibold text-[var(--text-primary)]">
                      {item.evidence_id}
                    </span>
                    <span className="truncate font-medium text-[var(--text-primary)]">
                      {item.original_filename}
                    </span>
                    <span className="font-mono text-[10px] tabular-nums text-[var(--text-secondary)]">
                      {formatSize(item.size_bytes)}
                    </span>
                    {check && (
                      <StatusBadge tone={check.status === "verified" ? "ok" : "critical"}>
                        {check.status === "verified" ? "Íntegro" : check.status}
                      </StatusBadge>
                    )}
                  </div>
                  <div className="mt-0.5 flex flex-wrap items-center gap-2 font-mono text-[10px] text-[var(--text-secondary)]">
                    <span>SHA-256: {item.sha256_hash.slice(0, 16)}...</span>
                    <span>{item.uploaded_at_utc.slice(0, 16).replace("T", " ")} UTC</span>
                  </div>
                  {item.notes && (
                    <p className="mt-0.5 text-[11px] text-[var(--text-secondary)]">{item.notes}</p>
                  )}
                </div>
                <div className="flex shrink-0 items-center gap-1">
                  <button
                    type="button"
                    title="Copiar SHA-256 completo"
                    onClick={() => void handleCopyHash(item.sha256_hash)}
                    className="cursor-pointer rounded border border-[var(--border)] p-1 text-[var(--text-secondary)] hover:bg-[var(--bg)] hover:text-[var(--text-primary)]"
                  >
                    <Copy size={13} aria-hidden="true" />
                  </button>
                  <button
                    type="button"
                    title="Verificar archivo en disco"
                    onClick={() => void handleVerify(item.evidence_id)}
                    className="cursor-pointer rounded border border-[var(--border)] p-1 text-[var(--text-secondary)] hover:bg-[var(--bg)] hover:text-[var(--ok)]"
                  >
                    {check?.status === "tampered" || check?.status === "missing" ? (
                      <Warning size={13} className="text-[var(--critical)]" aria-hidden="true" />
                    ) : check?.status === "verified" ? (
                      <CheckCircle size={13} className="text-[var(--ok)]" aria-hidden="true" />
                    ) : (
                      <ShieldCheck size={13} aria-hidden="true" />
                    )}
                  </button>
                  <button
                    type="button"
                    title="Descargar archivo"
                    onClick={() => void downloadEvidenceFile(item)}
                    className="cursor-pointer rounded border border-[var(--border)] p-1 text-[var(--text-secondary)] hover:bg-[var(--bg)] hover:text-[var(--text-primary)]"
                  >
                    <DownloadSimple size={13} aria-hidden="true" />
                  </button>
                  <button
                    type="button"
                    title="Eliminar evidencia"
                    onClick={() => void handleDelete(item.evidence_id)}
                    className="cursor-pointer rounded border border-[var(--border)] p-1 text-[var(--text-secondary)] hover:bg-[var(--critical)]/10 hover:text-[var(--critical)]"
                  >
                    <Trash size={13} aria-hidden="true" />
                  </button>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
