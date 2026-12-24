import { useRef, useState, type FormEvent } from "react";
import {
  ClockCounterClockwise,
  Database,
  Eye,
  FileMagnifyingGlass,
  ShieldWarning,
  UploadSimple,
} from "@phosphor-icons/react";

import { ApiError } from "../api/ratClient";
import { scanFile } from "../api/shadowClient";
import type { EvaluatedActivity } from "../types/rat";
import type { DispositionStatus, ShadowDataScanRecord } from "../types/shadow";
import { computeShadowKpis, formatBytes } from "../utils/shadowMetrics";
import { StatusBadge, type BadgeTone } from "./StatusBadge";

interface ShadowDataPanelProps {
  scans: ShadowDataScanRecord[];
  ratEntries: EvaluatedActivity[];
  loading: boolean;
  connected: boolean;
  onScanCompleted: (record: ShadowDataScanRecord) => Promise<void>;
  onInspectScan: (scan: ShadowDataScanRecord) => void;
}

const DISPOSITION_META: Record<DispositionStatus, { label: string; tone: BadgeTone }> = {
  pending: { label: "Pendiente", tone: "warning" },
  confirmed_shadow_data: { label: "Shadow Data", tone: "critical" },
  mapped_to_rat: { label: "Mapeado a RAT", tone: "ok" },
  false_positive: { label: "Falso positivo", tone: "neutral" },
};

export function ShadowDataPanel({
  scans,
  ratEntries,
  loading,
  connected,
  onScanCompleted,
  onInspectScan,
}: ShadowDataPanelProps) {
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [department, setDepartment] = useState("");
  const [linkedRatId, setLinkedRatId] = useState("");
  const [scanning, setScanning] = useState(false);
  const [scanError, setScanError] = useState<string | null>(null);

  const kpis = computeShadowKpis(scans);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    if (!selectedFile) {
      setScanError("Selecciona un archivo .csv o .xlsx para analizar.");
      return;
    }

    setScanning(true);
    setScanError(null);
    try {
      const record = await scanFile(selectedFile, {
        departmentDeclared: department,
        linkedRatId,
      });
      setSelectedFile(null);
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
      await onScanCompleted(record);
    } catch (err) {
      if (err instanceof ApiError) {
        setScanError(err.message);
      } else {
        setScanError("No se pudo analizar el archivo en la API local.");
      }
    } finally {
      setScanning(false);
    }
  };

  const kpiCards = [
    {
      label: "Escaneos realizados",
      value: String(kpis.totalScans),
      detail: "Solo metadatos persistidos",
      icon: FileMagnifyingGlass,
      toneClass: "text-[var(--text-primary)]",
    },
    {
      label: "Hallazgos críticos",
      value: String(kpis.criticalFindings),
      detail: "Indicios Art. 9 sin cobertura",
      icon: ShieldWarning,
      toneClass: kpis.criticalFindings > 0 ? "text-[var(--critical)]" : "text-[var(--text-primary)]",
    },
    {
      label: "Pendientes DPO",
      value: String(kpis.pendingDispositions),
      detail: "Esperando disposición humana",
      icon: ClockCounterClockwise,
      toneClass: kpis.pendingDispositions > 0 ? "text-[var(--warning)]" : "text-[var(--ok)]",
    },
    {
      label: "Columnas PII detectadas",
      value: String(kpis.totalPiiColumns),
      detail: "Agregadas sin valores crudos",
      icon: Database,
      toneClass: "text-[var(--accent)]",
    },
  ];

  return (
    <div className="space-y-5">
      <section aria-label="Indicadores de Shadow Data" className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {kpiCards.map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.label} className="rounded border border-[var(--border)] bg-[var(--surface)] px-4 py-3.5">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-medium text-[var(--text-secondary)]">{card.label}</span>
                <Icon size={16} className="text-[var(--text-secondary)]" aria-hidden="true" />
              </div>
              {loading ? (
                <div className="mt-2.5 space-y-2">
                  <div className="h-7 w-14 animate-pulse rounded bg-[var(--border)]" />
                  <div className="h-3.5 w-28 animate-pulse rounded bg-[var(--border)]/70" />
                </div>
              ) : (
                <>
                  <p className={`mt-1.5 font-heading text-2xl font-bold tracking-tight tabular-nums ${card.toneClass}`}>
                    {card.value}
                  </p>
                  <p className="mt-0.5 text-xs text-[var(--text-secondary)]">{card.detail}</p>
                </>
              )}
            </div>
          );
        })}
      </section>

      <section className="rounded border border-[var(--border)] bg-[var(--surface)] p-4">
        <div className="mb-3 flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
          <h2 className="font-heading text-base font-bold text-[var(--text-primary)]">
            Analizar archivo local (.csv / .xlsx)
          </h2>
          <span className="text-[11px] text-[var(--text-secondary)] tabular-nums">
            Máx. 5 MB · 500 filas/hoja · 150 cols · Cero almacenamiento de filas crudas
          </span>
        </div>

        {scanError && (
          <div className="mb-3 rounded border border-[var(--critical)]/40 bg-[var(--critical)]/10 p-2.5 text-xs text-[var(--critical)]">
            {scanError}
          </div>
        )}

        <form onSubmit={handleSubmit} className="grid grid-cols-1 gap-3 md:grid-cols-12 md:items-end">
          <label className="block md:col-span-5">
            <span className="text-[11px] text-[var(--text-secondary)]">Archivo a inspeccionar</span>
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv,.xlsx"
              disabled={!connected || scanning}
              onChange={(e) => setSelectedFile(e.target.files?.[0] ?? null)}
              className="mt-1 block w-full cursor-pointer rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs text-[var(--text-primary)] file:mr-3 file:cursor-pointer file:rounded file:border-0 file:bg-[var(--surface)] file:px-2 file:py-0.5 file:text-xs file:font-medium file:text-[var(--text-primary)]"
            />
          </label>

          <label className="block md:col-span-2">
            <span className="text-[11px] text-[var(--text-secondary)]">Departamento (opcional)</span>
            <input
              type="text"
              value={department}
              disabled={!connected || scanning}
              onChange={(e) => setDepartment(e.target.value)}
              placeholder="Ej. Marketing"
              className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none"
            />
          </label>

          <label className="block md:col-span-3">
            <span className="text-[11px] text-[var(--text-secondary)]">RAT vinculado (opcional)</span>
            <select
              value={linkedRatId}
              disabled={!connected || scanning}
              onChange={(e) => setLinkedRatId(e.target.value)}
              className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none"
            >
              <option value="">Sin vincular (detectar Shadow Data)</option>
              {ratEntries.map((entry) => (
                <option key={entry.activity.id} value={entry.activity.id}>
                  {entry.activity.id} · {entry.activity.name}
                </option>
              ))}
            </select>
          </label>

          <div className="md:col-span-2">
            <button
              type="submit"
              disabled={!connected || scanning || !selectedFile}
              className="inline-flex w-full cursor-pointer items-center justify-center gap-1.5 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)] transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <UploadSimple size={14} weight="bold" aria-hidden="true" />
              {scanning ? "Analizando..." : "Analizar"}
            </button>
          </div>
        </form>
      </section>

      <section className="rounded border border-[var(--border)] bg-[var(--surface)]">
        <div className="border-b border-[var(--border)] px-4 py-3">
          <h2 className="font-heading text-base font-bold text-[var(--text-primary)]">
            Historial de escaneos ({scans.length})
          </h2>
        </div>

        {loading ? (
          <div className="space-y-3 p-4">
            {[1, 2].map((n) => (
              <div key={n} className="h-12 w-full animate-pulse rounded bg-[var(--border)]/60" />
            ))}
          </div>
        ) : scans.length === 0 ? (
          <div className="px-6 py-10 text-center">
            <p className="font-heading text-base font-semibold text-[var(--text-primary)]">
              Sin escaneos de Shadow Data registrados
            </p>
            <p className="mt-1.5 text-xs text-[var(--text-secondary)]">
              Sube un archivo local o prueba los datasets ficticios de{" "}
              <code className="rounded border border-[var(--border)] bg-[var(--bg)] px-1.5 py-0.5 font-mono text-[11px]">
                sample_data/shadow_data/
              </code>
              .
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[780px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-[var(--border)] bg-[var(--bg)]/60 text-[11px] font-medium tracking-wide text-[var(--text-secondary)] uppercase">
                  <th className="px-4 py-2.5">Scan ID</th>
                  <th className="px-4 py-2.5">Archivo</th>
                  <th className="px-4 py-2.5">Formato / Tamaño</th>
                  <th className="px-4 py-2.5">Filas / Cols</th>
                  <th className="px-4 py-2.5">Cols PII</th>
                  <th className="px-4 py-2.5">Hallazgos</th>
                  <th className="px-4 py-2.5">Disposición DPO</th>
                  <th className="px-4 py-2.5 text-right">Acción</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]">
                {scans.map((scan) => {
                  const criticalCount = scan.shadow_findings.filter((f) => f.severity === "critical").length;
                  const meta = DISPOSITION_META[scan.dpo_disposition];
                  return (
                    <tr key={scan.scan_id} className="transition-colors hover:bg-[var(--bg)]/50">
                      <td className="px-4 py-3 font-mono text-[11px] font-medium text-[var(--text-primary)] tabular-nums">
                        {scan.scan_id}
                      </td>
                      <td className="px-4 py-3">
                        <button
                          type="button"
                          onClick={() => onInspectScan(scan)}
                          className="cursor-pointer text-left font-medium text-[var(--text-primary)] hover:underline"
                        >
                          {scan.filename_sanitized}
                        </button>
                        <div className="mt-0.5 text-[11px] text-[var(--text-secondary)]">
                          {scan.department_declared || "Sin depto."} · {scan.linked_rat_id || "Sin RAT"}
                        </div>
                      </td>
                      <td className="px-4 py-3 text-[var(--text-secondary)] uppercase tabular-nums">
                        {scan.file_format} · {formatBytes(scan.file_size_bytes)}
                      </td>
                      <td className="px-4 py-3 text-[var(--text-secondary)] tabular-nums">
                        {scan.rows_sampled} / {scan.columns_analyzed}
                      </td>
                      <td className="px-4 py-3 font-medium text-[var(--text-primary)] tabular-nums">
                        {scan.column_findings.length}
                      </td>
                      <td className="px-4 py-3 tabular-nums">
                        {scan.shadow_findings.length === 0 ? (
                          <StatusBadge tone="ok">0 · Cubierto</StatusBadge>
                        ) : criticalCount > 0 ? (
                          <StatusBadge tone="critical">
                            {scan.shadow_findings.length} ({criticalCount} crít.)
                          </StatusBadge>
                        ) : (
                          <StatusBadge tone="warning">{scan.shadow_findings.length} señal(es)</StatusBadge>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        <StatusBadge tone={meta.tone}>{meta.label}</StatusBadge>
                      </td>
                      <td className="px-4 py-3 text-right">
                        <button
                          type="button"
                          onClick={() => onInspectScan(scan)}
                          title="Inspeccionar hallazgos"
                          aria-label={`Inspeccionar ${scan.scan_id}`}
                          className="inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded border border-[var(--border)] text-[var(--text-primary)] hover:bg-[var(--bg)]"
                        >
                          <Eye size={14} aria-hidden="true" />
                        </button>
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
