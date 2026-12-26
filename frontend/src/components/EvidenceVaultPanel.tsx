import { useCallback, useEffect, useRef, useState, type ChangeEvent } from "react";
import {
  CheckCircle,
  Copy,
  DownloadSimple,
  FolderLock,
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
  verifyAllEvidences,
} from "../api/evidencesClient";
import type {
  EvidenceBulkVerifyResponse,
  EvidenceEntityType,
  EvidenceVaultItem,
} from "../types/evidences";
import { EmptyState } from "./EmptyState";
import { StatusBadge } from "./StatusBadge";

interface EvidenceVaultPanelProps {
  activeWorkspace: string;
  onNotify?: (message: string) => void;
}

const ENTITY_LABELS: Record<EvidenceEntityType, string> = {
  rat: "RAT Vivo",
  vendors: "Proveedor Art. 28",
  capa: "Plan CAPA",
  training: "Formación Art. 39",
  incidents: "Incidente SOC ↔ DPO",
  dpo_opinions: "Dictamen DPO",
};

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function EvidenceVaultPanel({ activeWorkspace, onNotify }: EvidenceVaultPanelProps) {
  const [items, setItems] = useState<EvidenceVaultItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filterType, setFilterType] = useState<EvidenceEntityType | "all">("all");
  const [uploadType, setUploadType] = useState<EvidenceEntityType>("rat");
  const [uploadEntityId, setUploadEntityId] = useState("RAT-001");
  const [uploadNotes, setUploadNotes] = useState("");
  const [uploading, setUploading] = useState(false);
  const [verifying, setVerifying] = useState(false);
  const [bulkResult, setBulkResult] = useState<EvidenceBulkVerifyResponse | null>(null);
  const fileRef = useRef<HTMLInputElement | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await listEvidences(filterType === "all" ? undefined : filterType);
      setItems(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error cargando Bóveda de Evidencias.");
    } finally {
      setLoading(false);
    }
  }, [filterType]);

  useEffect(() => {
    void load();
  }, [load, activeWorkspace]);

  const handleBulkVerify = async () => {
    setVerifying(true);
    setError(null);
    try {
      const res = await verifyAllEvidences();
      setBulkResult(res);
      onNotify?.(
        res.tampered_count === 0 && res.missing_count === 0
          ? `Integridad verificada: ${res.verified_count}/${res.total} evidencias íntegras.`
          : `Alerta de integridad: ${res.tampered_count} alteradas, ${res.missing_count} ausentes.`,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error en verificación masiva.");
    } finally {
      setVerifying(false);
    }
  };

  const handleUpload = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file || !uploadEntityId.trim()) return;
    setUploading(true);
    setError(null);
    try {
      const created = await uploadEvidence(file, uploadType, uploadEntityId.trim(), uploadNotes);
      setUploadNotes("");
      setBulkResult(null);
      await load();
      onNotify?.(`Evidencia ${created.evidence_id} custodiada con SHA-256.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al subir archivo.");
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (evidenceId: string) => {
    try {
      await deleteEvidence(evidenceId);
      setItems((prev) => prev.filter((i) => i.evidence_id !== evidenceId));
      onNotify?.(`Evidencia ${evidenceId} eliminada y registrada en Libro Mayor.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo eliminar la evidencia.");
    }
  };

  const statusById = new Map(bulkResult?.items.map((r) => [r.evidence_id, r.status]) ?? []);

  return (
    <div className="space-y-4">
      <section className="rounded border border-[var(--border)] bg-[var(--surface)] p-4">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--border)] pb-3">
          <div className="flex items-center gap-2">
            <FolderLock size={18} className="text-[var(--text-primary)]" aria-hidden="true" />
            <div>
              <h2 className="font-heading text-sm font-bold text-[var(--text-primary)]">
                Bóveda Local de Evidencias SHA-256
              </h2>
              <p className="text-xs text-[var(--text-secondary)]">
                Custodia local aislada por workspace (data/workspaces/{activeWorkspace}/evidences) con huella criptográfica verificable.
              </p>
            </div>
          </div>
          <button
            type="button"
            disabled={verifying}
            onClick={() => void handleBulkVerify()}
            className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
          >
            <ShieldCheck size={14} aria-hidden="true" />
            {verifying ? "Verificando..." : "Verificar integridad masiva"}
          </button>
        </div>

        <div className="mt-3 flex flex-wrap items-end gap-2 rounded border border-[var(--border)] bg-[var(--bg)] p-3 text-xs">
          <div>
            <label className="block text-[10px] font-semibold uppercase text-[var(--text-secondary)]">
              Módulo vinculado
            </label>
            <select
              value={uploadType}
              onChange={(e) => setUploadType(e.target.value as EvidenceEntityType)}
              className="mt-1 rounded border border-[var(--border)] bg-[var(--surface)] px-2 py-1 text-xs text-[var(--text-primary)]"
            >
              {Object.entries(ENTITY_LABELS).map(([key, label]) => (
                <option key={key} value={key}>
                  {label}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-[10px] font-semibold uppercase text-[var(--text-secondary)]">
              ID Entidad
            </label>
            <input
              type="text"
              value={uploadEntityId}
              onChange={(e) => setUploadEntityId(e.target.value)}
              placeholder="RAT-001, VND-001..."
              className="mt-1 w-32 rounded border border-[var(--border)] bg-[var(--surface)] px-2 py-1 font-mono text-xs text-[var(--text-primary)]"
            />
          </div>
          <div className="min-w-[180px] flex-1">
            <label className="block text-[10px] font-semibold uppercase text-[var(--text-secondary)]">
              Descripción breve (sin PII)
            </label>
            <input
              type="text"
              value={uploadNotes}
              onChange={(e) => setUploadNotes(e.target.value)}
              placeholder="Ej. Contrato DPA firmado o certificado ISO 27001"
              className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--surface)] px-2 py-1 text-xs text-[var(--text-primary)]"
            />
          </div>
          <button
            type="button"
            disabled={uploading || !uploadEntityId.trim()}
            onClick={() => fileRef.current?.click()}
            className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--border)] bg-[var(--surface)] px-3 py-1.5 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--bg)] disabled:opacity-50"
          >
            <UploadSimple size={14} aria-hidden="true" />
            {uploading ? "Subiendo..." : "Subir archivo"}
          </button>
          <input
            ref={fileRef}
            type="file"
            accept=".pdf,.png,.jpg,.jpeg,.docx,.txt,.json"
            className="hidden"
            onChange={(e) => void handleUpload(e)}
          />
        </div>

        {bulkResult && (
          <div className="mt-3 flex flex-wrap items-center gap-3 rounded border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-xs">
            {bulkResult.tampered_count === 0 && bulkResult.missing_count === 0 ? (
              <CheckCircle size={15} className="text-[var(--ok)]" aria-hidden="true" />
            ) : (
              <Warning size={15} className="text-[var(--critical)]" aria-hidden="true" />
            )}
            <span className="font-medium text-[var(--text-primary)]">
              Verificación en disco: {bulkResult.verified_count}/{bulkResult.total} íntegras
            </span>
            {bulkResult.tampered_count > 0 && (
              <StatusBadge tone="critical">{bulkResult.tampered_count} alteradas</StatusBadge>
            )}
            {bulkResult.missing_count > 0 && (
              <StatusBadge tone="warning">{bulkResult.missing_count} ausentes</StatusBadge>
            )}
          </div>
        )}

        {error && <p className="mt-2 text-xs text-[var(--critical)]">{error}</p>}

        <div className="mt-3 flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={() => setFilterType("all")}
            className={`cursor-pointer rounded border px-2 py-1 text-[11px] font-medium ${
              filterType === "all"
                ? "border-[var(--text-primary)] bg-[var(--text-primary)] text-[var(--surface)]"
                : "border-[var(--border)] bg-[var(--bg)] text-[var(--text-secondary)]"
            }`}
          >
            Todas ({items.length})
          </button>
          {(Object.keys(ENTITY_LABELS) as EvidenceEntityType[]).map((key) => (
            <button
              key={key}
              type="button"
              onClick={() => setFilterType(key)}
              className={`cursor-pointer rounded border px-2 py-1 text-[11px] font-medium ${
                filterType === key
                  ? "border-[var(--text-primary)] bg-[var(--text-primary)] text-[var(--surface)]"
                  : "border-[var(--border)] bg-[var(--bg)] text-[var(--text-secondary)]"
              }`}
            >
              {ENTITY_LABELS[key]}
            </button>
          ))}
        </div>
      </section>

      <section className="rounded border border-[var(--border)] bg-[var(--surface)]">
        {loading ? (
          <p className="p-6 text-center text-xs text-[var(--text-secondary)]">
            Cargando bóveda de evidencias...
          </p>
        ) : items.length === 0 ? (
          <div className="p-6">
            <EmptyState
              title="Sin evidencias custodiadas"
              description="Sube contratos DPA, actas de bloqueo, informes de pentest o dictámenes firmados para sellar su huella SHA-256."
            />
          </div>
        ) : (
          <div className="max-h-[55vh] overflow-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead className="sticky top-0 z-10 border-b border-[var(--border)] bg-[var(--surface)] text-[10px] font-semibold uppercase tracking-wider text-[var(--text-secondary)]">
                <tr>
                  <th className="px-3 py-2.5">ID</th>
                  <th className="px-3 py-2.5">Archivo</th>
                  <th className="px-3 py-2.5">Entidad</th>
                  <th className="px-3 py-2.5">SHA-256</th>
                  <th className="px-3 py-2.5">Tamaño</th>
                  <th className="px-3 py-2.5">Integridad</th>
                  <th className="px-3 py-2.5 text-right">Acciones</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]">
                {items.map((item) => {
                  const st = statusById.get(item.evidence_id);
                  return (
                    <tr key={item.evidence_id} className="hover:bg-[var(--bg)]/70">
                      <td className="whitespace-nowrap px-3 py-2.5 font-mono font-semibold text-[var(--text-primary)]">
                        {item.evidence_id}
                      </td>
                      <td className="px-3 py-2.5">
                        <p className="font-medium text-[var(--text-primary)]">
                          {item.original_filename}
                        </p>
                        {item.notes && (
                          <p className="text-[11px] text-[var(--text-secondary)]">{item.notes}</p>
                        )}
                      </td>
                      <td className="whitespace-nowrap px-3 py-2.5">
                        <span className="rounded border border-[var(--border)] bg-[var(--bg)] px-1.5 py-0.5 font-mono text-[10px] text-[var(--text-primary)]">
                          {ENTITY_LABELS[item.entity_type]} · {item.entity_id}
                        </span>
                      </td>
                      <td className="whitespace-nowrap px-3 py-2.5 font-mono text-[11px] text-[var(--text-secondary)]">
                        <button
                          type="button"
                          title="Copiar SHA-256"
                          onClick={() => {
                            void navigator.clipboard.writeText(item.sha256_hash);
                            onNotify?.("SHA-256 copiado.");
                          }}
                          className="inline-flex cursor-pointer items-center gap-1 hover:text-[var(--text-primary)]"
                        >
                          {item.sha256_hash.slice(0, 14)}...
                          <Copy size={11} aria-hidden="true" />
                        </button>
                      </td>
                      <td className="whitespace-nowrap px-3 py-2.5 font-mono tabular-nums text-[var(--text-secondary)]">
                        {formatBytes(item.size_bytes)}
                      </td>
                      <td className="whitespace-nowrap px-3 py-2.5">
                        {st ? (
                          <StatusBadge tone={st === "verified" ? "ok" : "critical"}>
                            {st === "verified" ? "Íntegro" : st}
                          </StatusBadge>
                        ) : (
                          <StatusBadge tone="neutral">Sellado</StatusBadge>
                        )}
                      </td>
                      <td className="whitespace-nowrap px-3 py-2.5 text-right">
                        <div className="inline-flex items-center gap-1">
                          <button
                            type="button"
                            title="Descargar"
                            onClick={() => void downloadEvidenceFile(item)}
                            className="cursor-pointer rounded border border-[var(--border)] p-1 text-[var(--text-secondary)] hover:bg-[var(--bg)] hover:text-[var(--text-primary)]"
                          >
                            <DownloadSimple size={13} aria-hidden="true" />
                          </button>
                          <button
                            type="button"
                            title="Eliminar"
                            onClick={() => void handleDelete(item.evidence_id)}
                            className="cursor-pointer rounded border border-[var(--border)] p-1 text-[var(--text-secondary)] hover:bg-[var(--critical)]/10 hover:text-[var(--critical)]"
                          >
                            <Trash size={13} aria-hidden="true" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
