import { useMemo, useState } from "react";
import {
  Buildings,
  DownloadSimple,
  EnvelopeSimple,
  Eye,
  Globe,
  PencilSimple,
  Plus,
  ShieldWarning,
  Trash,
  WarningCircle,
} from "@phosphor-icons/react";

import { downloadVendorsExport } from "../api/vendorsClient";
import type { ExportFormat } from "../types/rat";
import type { DPAStatus, EvaluatedVendor, VendorCriticality } from "../types/vendors";
import {
  computeVendorKpis,
  CRITICALITY_LABELS,
  CRITICALITY_TONES,
  DPA_LABELS,
  DPA_TONES,
  getTiaBadgeMeta,
  sortVendorsByRisk,
} from "../utils/vendorMetrics";
import { buildVendorDpaFollowupEmail } from "../utils/followupEmails";
import { AlertGuidePopover } from "./AlertGuidePopover";
import { EmptyState } from "./EmptyState";
import { LegalArticleTag } from "./LegalArticleTag";
import { StatusBadge } from "./StatusBadge";

interface VendorsPanelProps {
  vendors: EvaluatedVendor[];
  loading: boolean;
  onInspect: (vendorId: string) => void;
  onEdit: (item: EvaluatedVendor) => void;
  onDelete: (vendorId: string) => Promise<void>;
  onCreateNew: () => void;
  onOpenTemplates?: () => void;
  onOpenCsvImport?: () => void;
  onNotify?: (message: string) => void;
}

const EXPORT_FORMATS: { format: ExportFormat; label: string }[] = [
  { format: "pdf", label: "PDF" },
  { format: "csv", label: "CSV" },
  { format: "markdown", label: "MD" },
  { format: "json", label: "JSON" },
];

export function VendorsPanel({
  vendors,
  loading,
  onInspect,
  onEdit,
  onDelete,
  onCreateNew,
  onOpenTemplates,
  onOpenCsvImport,
  onNotify,
}: VendorsPanelProps) {
  const [dpaFilter, setDpaFilter] = useState<DPAStatus | "ALL">("ALL");
  const [critFilter, setCritFilter] = useState<VendorCriticality | "ALL">("ALL");
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [exporting, setExporting] = useState<ExportFormat | null>(null);
  const [exportError, setExportError] = useState<string | null>(null);

  const kpis = useMemo(() => computeVendorKpis(vendors), [vendors]);
  const visible = useMemo(() => {
    const filtered = vendors.filter((item) => {
      if (dpaFilter !== "ALL" && item.vendor.dpa_status !== dpaFilter) {
        return false;
      }
      if (critFilter !== "ALL" && item.vendor.criticality !== critFilter) {
        return false;
      }
      return true;
    });
    return sortVendorsByRisk(filtered);
  }, [vendors, dpaFilter, critFilter]);

  const handleExport = async (format: ExportFormat) => {
    setExporting(format);
    setExportError(null);
    try {
      await downloadVendorsExport(format);
    } catch (err) {
      setExportError(err instanceof Error ? err.message : "No se pudo exportar encargados.");
    } finally {
      setExporting(null);
    }
  };

  const handleDelete = async (vendorId: string) => {
    setDeletingId(vendorId);
    try {
      await onDelete(vendorId);
      setConfirmDeleteId(null);
    } finally {
      setDeletingId(null);
    }
  };

  const cards = [
    {
      label: "Encargados Art. 28",
      value: String(kpis.total),
      detail: "Registro activo de terceros",
      icon: Buildings,
      toneClass: "text-[var(--text-primary)]",
    },
    {
      label: "DPA ausente / vencido",
      value: String(kpis.dpaGaps),
      detail: "Requiere acción Art. 28.3",
      icon: WarningCircle,
      toneClass: kpis.dpaGaps > 0 ? "text-[var(--critical)]" : "text-[var(--ok)]",
    },
    {
      label: "Transferencias int.",
      value: String(kpis.internationalTransfers),
      detail: "Revisión Arts. 44–49 RGPD",
      icon: Globe,
      toneClass: kpis.internationalTransfers > 0 ? "text-[var(--warning)]" : "text-[var(--text-primary)]",
    },
    {
      label: "RAT impactados",
      value: String(kpis.impactedRatCount),
      detail: "Tratamientos con señales abiertas",
      icon: ShieldWarning,
      toneClass: kpis.impactedRatCount > 0 ? "text-[var(--warning)]" : "text-[var(--ok)]",
    },
  ];

  return (
    <div className="space-y-5">
      <section className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {cards.map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.label} className="rounded border border-[var(--border)] bg-[var(--surface)] px-4 py-3.5">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-medium text-[var(--text-secondary)]">{card.label}</span>
                <Icon size={16} className="text-[var(--text-secondary)]" aria-hidden="true" />
              </div>
              <p className={`mt-1.5 font-heading text-2xl font-bold tabular-nums ${card.toneClass}`}>
                {loading ? "—" : card.value}
              </p>
              <p className="mt-0.5 text-xs text-[var(--text-secondary)]">{card.detail}</p>
            </div>
          );
        })}
      </section>

      <section className="rounded border border-[var(--border)] bg-[var(--surface)]">
        <div className="flex flex-col gap-3 border-b border-[var(--border)] px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="font-heading text-sm font-bold text-[var(--text-primary)]">
              Registro de Encargados del Tratamiento ({visible.length}/{vendors.length})
            </h2>
            <p className="text-xs text-[var(--text-secondary)]">
              Priorizados por severidad determinista Art. 28 RGPD y cruce con tratamientos RAT.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Filtrar por estado DPA"
              value={dpaFilter}
              onChange={(e) => setDpaFilter(e.target.value as DPAStatus | "ALL")}
              className="rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs text-[var(--text-primary)]"
            >
              <option value="ALL">Todos los DPA</option>
              {(Object.keys(DPA_LABELS) as DPAStatus[]).map((st) => (
                <option key={st} value={st}>
                  {DPA_LABELS[st]}
                </option>
              ))}
            </select>
            <select
              aria-label="Filtrar por criticidad"
              value={critFilter}
              onChange={(e) => setCritFilter(e.target.value as VendorCriticality | "ALL")}
              className="rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs text-[var(--text-primary)]"
            >
              <option value="ALL">Toda criticidad</option>
              {(Object.keys(CRITICALITY_LABELS) as VendorCriticality[]).map((c) => (
                <option key={c} value={c}>
                  {CRITICALITY_LABELS[c]}
                </option>
              ))}
            </select>
            <div className="inline-flex items-center rounded border border-[var(--border)] bg-[var(--bg)] p-0.5">
              <span className="inline-flex items-center px-1.5 text-[var(--text-secondary)]">
                <DownloadSimple size={14} aria-hidden="true" />
              </span>
              {EXPORT_FORMATS.map(({ format, label }) => (
                <button
                  key={format}
                  type="button"
                  disabled={exporting !== null}
                  onClick={() => void handleExport(format)}
                  className="cursor-pointer rounded px-2 py-1 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--surface)] disabled:opacity-50"
                >
                  {exporting === format ? "..." : label}
                </button>
              ))}
            </div>
            {onOpenTemplates && (
              <button
                type="button"
                onClick={onOpenTemplates}
                className="cursor-pointer rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--surface)]"
              >
                Desde plantilla
              </button>
            )}
            {onOpenCsvImport && (
              <button
                type="button"
                onClick={onOpenCsvImport}
                className="cursor-pointer rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--surface)]"
              >
                Importar CSV
              </button>
            )}
            <button
              type="button"
              onClick={onCreateNew}
              className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-2.5 py-1.5 text-xs font-medium text-[var(--surface)] hover:opacity-90"
            >
              <Plus size={13} weight="bold" aria-hidden="true" />
              Nuevo
            </button>
          </div>
        </div>

        {exportError && <p className="px-4 pt-2 text-xs text-[var(--critical)]">{exportError}</p>}

        <div className="max-h-[65vh] overflow-auto">
          <table className="w-full min-w-[820px] border-collapse text-left text-xs">
            <thead>
              <tr className="sticky top-0 z-10 border-b border-[var(--border)] bg-[var(--bg)] text-[11px] font-medium uppercase tracking-wide text-[var(--text-secondary)]">
                <th className="px-4 py-2.5">ID</th>
                <th className="px-4 py-2.5">Proveedor / Servicio</th>
                <th className="px-4 py-2.5">
                  <LegalArticleTag
                    framework="RGPD"
                    reference="Arts. 44-49"
                    label="País / Transf."
                    className="text-[11px] font-medium uppercase tracking-wide text-[var(--text-secondary)]"
                  />
                </th>
                <th className="px-4 py-2.5">
                  <LegalArticleTag
                    framework="RGPD"
                    reference="Art. 28"
                    label="DPA"
                    className="text-[11px] font-medium uppercase tracking-wide text-[var(--text-secondary)]"
                  />
                </th>
                <th className="px-4 py-2.5">Criticidad</th>
                <th className="px-4 py-2.5">RAT vinculados</th>
                <th className="px-4 py-2.5 text-right">Señales</th>
                <th className="px-4 py-2.5 text-right">Acciones</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border)]">
              {visible.length === 0 ? (
                <tr>
                  <td colSpan={8} className="p-4">
                    <EmptyState
                      title="Sin encargados del tratamiento"
                      description="Registra tus proveedores Art. 28 RGPD para controlar el estado de sus contratos DPA, transferencias TIA y seguridad NIS2."
                      actionLabel="Nuevo tercero"
                      onAction={onCreateNew}
                    />
                  </td>
                </tr>
              ) : (
                visible.map((item) => {
                  const { vendor, signals } = item;
                  const hasCritical = signals.some((s) => s.severity === "critical");
                  const isConfirming = confirmDeleteId === vendor.id;
                  const tiaBadge = getTiaBadgeMeta(vendor, item.latest_tia);
                  return (
                    <tr key={vendor.id} className="hover:bg-[var(--bg)]/50">
                      <td className="px-4 py-3 font-mono text-[11px] font-medium whitespace-nowrap text-[var(--text-primary)] tabular-nums">
                        {vendor.id}
                      </td>
                      <td className="px-4 py-3">
                        <button
                          type="button"
                          onClick={() => onInspect(vendor.id)}
                          className="cursor-pointer text-left font-medium text-[var(--text-primary)] hover:underline"
                        >
                          {vendor.name}
                        </button>
                        <div className="text-[11px] text-[var(--text-secondary)]">
                          {vendor.service_category}
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="font-mono text-[11px] text-[var(--text-primary)]">
                            {vendor.country}
                          </span>
                          {vendor.international_transfer && (
                            <StatusBadge tone="warning">Transf. Int.</StatusBadge>
                          )}
                          {tiaBadge && (
                            <StatusBadge tone={tiaBadge.tone}>{tiaBadge.label}</StatusBadge>
                          )}
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex flex-wrap items-center gap-1">
                          <StatusBadge tone={DPA_TONES[vendor.dpa_status]}>
                            {DPA_LABELS[vendor.dpa_status]}
                          </StatusBadge>
                          {(vendor.dpa_status === "missing" || vendor.dpa_status === "expired") && (
                            <>
                              <AlertGuidePopover guideId="dpa_missing" />
                              <button
                                type="button"
                                title="Copiar correo de seguimiento DPA"
                                onClick={() => {
                                  const mail = buildVendorDpaFollowupEmail({
                                    vendorId: vendor.id,
                                    vendorName: vendor.name,
                                    dpaStatus: DPA_LABELS[vendor.dpa_status],
                                  });
                                  void navigator.clipboard?.writeText(mail);
                                  onNotify?.(`Correo de seguimiento DPA copiado (${vendor.id}).`);
                                }}
                                className="inline-flex cursor-pointer items-center gap-0.5 rounded border border-[var(--border)] bg-[var(--bg)] px-1.5 py-0.5 text-[10px] font-medium text-[var(--text-primary)] hover:bg-[var(--surface)]"
                              >
                                <EnvelopeSimple size={11} aria-hidden="true" />
                                Copiar correo
                              </button>
                            </>
                          )}
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <StatusBadge tone={CRITICALITY_TONES[vendor.criticality]}>
                          {CRITICALITY_LABELS[vendor.criticality]}
                        </StatusBadge>
                      </td>
                      <td className="px-4 py-3 font-mono text-[11px] text-[var(--text-secondary)]">
                        {vendor.linked_rat_ids.join(", ") || "—"}
                      </td>
                      <td className="px-4 py-3 text-right tabular-nums">
                        {signals.length > 0 ? (
                          <StatusBadge tone={hasCritical ? "critical" : "warning"}>
                            {signals.length}
                          </StatusBadge>
                        ) : (
                          <StatusBadge tone="ok">0</StatusBadge>
                        )}
                      </td>
                      <td className="px-4 py-3 text-right">
                        <div className="inline-flex items-center gap-1">
                          <button
                            type="button"
                            onClick={() => onInspect(vendor.id)}
                            title="Ver checklist Art. 28.3 y señales"
                            className="inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded border border-[var(--border)] text-[var(--text-primary)] hover:bg-[var(--bg)]"
                          >
                            <Eye size={14} aria-hidden="true" />
                          </button>
                          <button
                            type="button"
                            onClick={() => onEdit(item)}
                            title="Editar encargado"
                            className="inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded border border-[var(--border)] text-[var(--text-primary)] hover:bg-[var(--bg)]"
                          >
                            <PencilSimple size={14} aria-hidden="true" />
                          </button>
                          {isConfirming ? (
                            <button
                              type="button"
                              disabled={deletingId === vendor.id}
                              onClick={() => void handleDelete(vendor.id)}
                              className="cursor-pointer rounded border border-[var(--critical)] bg-[var(--critical)] px-2 py-1 text-[11px] font-medium text-white disabled:opacity-50"
                            >
                              {deletingId === vendor.id ? "..." : "Confirmar"}
                            </button>
                          ) : (
                            <button
                              type="button"
                              onClick={() => setConfirmDeleteId(vendor.id)}
                              title="Eliminar encargado"
                              className="inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded border border-[var(--border)] text-[var(--critical)] hover:bg-[var(--critical)]/10"
                            >
                              <Trash size={14} aria-hidden="true" />
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
