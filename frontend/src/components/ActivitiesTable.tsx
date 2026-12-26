import { useState } from "react";
import { Eye, MagnifyingGlass, PencilSimple, Plus, Trash } from "@phosphor-icons/react";

import type { EvaluatedActivity } from "../types/rat";
import {
  getAiActBadgeMeta,
  getDpiaBadgeMeta,
  type ActivityFilters,
  type ComplianceFilter,
} from "../utils/metrics";
import { AlertGuidePopover } from "./AlertGuidePopover";
import { LegalArticleTag } from "./LegalArticleTag";
import { StatusBadge } from "./StatusBadge";
import { Tooltip } from "./Tooltip";

interface ActivitiesTableProps {
  entries: EvaluatedActivity[];
  totalCount: number;
  departments: string[];
  filters: ActivityFilters;
  loading: boolean;
  onFiltersChange: (next: ActivityFilters) => void;
  onAudit: (activityId: string) => void;
  onEdit: (entry: EvaluatedActivity) => void;
  onDelete: (activityId: string) => Promise<void>;
  onCreateNew: () => void;
  onOpenTemplates?: () => void;
  onOpenCsvImport?: () => void;
  onOpenStarterKit?: () => void;
}

const STATUS_TABS: { value: ComplianceFilter; label: string }[] = [
  { value: "all", label: "Todos" },
  { value: "with_gaps", label: "Con brechas" },
  { value: "compliant", label: "Conformes" },
];

export function ActivitiesTable({
  entries,
  totalCount,
  departments,
  filters,
  loading,
  onFiltersChange,
  onAudit,
  onEdit,
  onDelete,
  onCreateNew,
  onOpenTemplates,
  onOpenCsvImport,
  onOpenStarterKit,
}: ActivitiesTableProps) {
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const handleConfirmDelete = async (activityId: string) => {
    setDeletingId(activityId);
    try {
      await onDelete(activityId);
    } finally {
      setDeletingId(null);
      setConfirmDeleteId(null);
    }
  };

  return (
    <section className="rounded border border-[var(--border)] bg-[var(--surface)]">
      <div className="flex flex-col gap-3 border-b border-[var(--border)] p-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="relative flex-1 lg:max-w-sm">
          <MagnifyingGlass
            size={15}
            className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-[var(--text-secondary)]"
            aria-hidden="true"
          />
          <input
            type="search"
            value={filters.search}
            onChange={(e) => onFiltersChange({ ...filters, search: e.target.value })}
            placeholder="Buscar por ID, nombre, finalidad o base legal..."
            className="w-full rounded border border-[var(--border)] bg-[var(--bg)] py-1.5 pr-3 pl-9 text-xs text-[var(--text-primary)] placeholder:text-[var(--text-secondary)] focus:border-[var(--accent)] focus:outline-none"
          />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Filtrar por departamento"
            value={filters.department}
            onChange={(e) => onFiltersChange({ ...filters, department: e.target.value })}
            className="rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none"
          >
            <option value="ALL">Todos los departamentos</option>
            {departments.map((dept) => (
              <option key={dept} value={dept}>
                {dept}
              </option>
            ))}
          </select>

          <div
            className="inline-flex rounded border border-[var(--border)] bg-[var(--bg)] p-0.5"
            role="group"
            aria-label="Filtrar por estado de cumplimiento"
          >
            {STATUS_TABS.map((tab) => {
              const active = filters.status === tab.value;
              return (
                <button
                  key={tab.value}
                  type="button"
                  onClick={() => onFiltersChange({ ...filters, status: tab.value })}
                  className={`cursor-pointer rounded px-2.5 py-1 text-xs font-medium transition-colors ${
                    active
                      ? "bg-[var(--surface)] text-[var(--text-primary)]"
                      : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                  }`}
                >
                  {tab.label}
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {loading ? (
        <div className="space-y-3 p-4">
          {[1, 2, 3].map((row) => (
            <div key={row} className="h-12 w-full animate-pulse rounded bg-[var(--border)]/60" />
          ))}
        </div>
      ) : entries.length === 0 ? (
        <div className="flex flex-col items-center justify-center px-6 py-12 text-center">
          <p className="font-heading text-base font-semibold text-[var(--text-primary)]">
            {totalCount === 0
              ? "El Registro de Actividades de Tratamiento está vacío"
              : "Ningún tratamiento coincide con los filtros actuales"}
          </p>
          <p className="mt-1.5 max-w-md text-xs text-[var(--text-secondary)]">
            {totalCount === 0 ? (
              <>
                Crea tu primer tratamiento Art. 30 o carga el perfil ficticio con{" "}
                <code className="rounded border border-[var(--border)] bg-[var(--bg)] px-1.5 py-0.5 font-mono text-[11px]">
                  python scripts/seed_demo_data.py
                </code>
              </>
            ) : (
              "Ajusta la búsqueda, el departamento o el filtro de estado."
            )}
          </p>
          {totalCount === 0 && (
            <div className="mt-4 flex flex-wrap justify-center gap-2">
              <button
                type="button"
                onClick={onCreateNew}
                className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)] hover:opacity-90"
              >
                <Plus size={14} weight="bold" aria-hidden="true" />
                Crear primer tratamiento
              </button>
              {onOpenStarterKit && (
                <button
                  type="button"
                  onClick={onOpenStarterKit}
                  className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--border)] bg-[var(--bg)] px-3 py-1.5 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--surface)]"
                >
                  Starter Kit (1 clic)
                </button>
              )}
              {onOpenTemplates && (
                <button
                  type="button"
                  onClick={onOpenTemplates}
                  className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--border)] bg-[var(--bg)] px-3 py-1.5 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--surface)]"
                >
                  Desde plantilla
                </button>
              )}
              {onOpenCsvImport && (
                <button
                  type="button"
                  onClick={onOpenCsvImport}
                  className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--border)] bg-[var(--bg)] px-3 py-1.5 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--surface)]"
                >
                  Importar CSV
                </button>
              )}
            </div>
          )}
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[820px] border-collapse text-left text-xs">
            <thead>
              <tr className="sticky top-0 z-10 border-b border-[var(--border)] bg-[var(--bg)] text-[11px] font-medium tracking-wide text-[var(--text-secondary)] uppercase">
                <th className="px-4 py-2.5">ID</th>
                <th className="px-4 py-2.5">Tratamiento / Departamento</th>
                <th className="px-4 py-2.5">Base Legal</th>
                <th className="px-4 py-2.5">Art. 9</th>
                <th className="px-4 py-2.5">Últ. Revisión</th>
                <th className="px-4 py-2.5">Señales</th>
                <th className="px-4 py-2.5">EIPD / IA</th>
                <th className="px-4 py-2.5">DPO</th>
                <th className="px-4 py-2.5 text-right">Acciones</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border)]">
              {entries.map((entry) => {
                const { activity, findings } = entry;
                const criticalCount = findings.filter((f) => f.severity === "critical").length;
                const confirming = confirmDeleteId === activity.id;

                return (
                  <tr
                    key={activity.id}
                    className="transition-colors hover:bg-[var(--bg)]/50"
                  >
                    <td className="px-4 py-3 font-mono text-[11px] font-medium text-[var(--text-primary)] tabular-nums">
                      {activity.id}
                    </td>
                    <td className="px-4 py-3">
                      <button
                        type="button"
                        onClick={() => onAudit(activity.id)}
                        className="cursor-pointer text-left font-medium text-[var(--text-primary)] hover:underline"
                      >
                        {activity.name}
                      </button>
                      <div className="mt-0.5 text-[11px] text-[var(--text-secondary)]">
                        {activity.department}
                      </div>
                    </td>
                    <td className="max-w-[200px] px-4 py-3 text-[var(--text-secondary)]">
                      <LegalArticleTag
                        label={activity.legal_basis}
                        reference={activity.legal_basis}
                        className="max-w-[180px] truncate text-xs text-[var(--text-secondary)]"
                      />
                    </td>
                    <td className="px-4 py-3">
                      {activity.has_special_categories ? (
                        <StatusBadge tone="warning">Sí</StatusBadge>
                      ) : (
                        <StatusBadge tone="neutral">No</StatusBadge>
                      )}
                    </td>
                    <td className="px-4 py-3 text-[var(--text-secondary)] tabular-nums">
                      {activity.last_reviewed_at}
                    </td>
                    <td className="px-4 py-3 tabular-nums">
                      {findings.length === 0 ? (
                        <StatusBadge tone="ok">0 · Conforme</StatusBadge>
                      ) : criticalCount > 0 ? (
                        <StatusBadge tone="critical">
                          {findings.length} ({criticalCount} crít.)
                        </StatusBadge>
                      ) : (
                        <StatusBadge tone="warning">{findings.length} señal(es)</StatusBadge>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap gap-1">
                        {(() => {
                          const dpiaMeta = getDpiaBadgeMeta(entry.latest_dpia_screening);
                          return <StatusBadge tone={dpiaMeta.tone}>{dpiaMeta.label}</StatusBadge>;
                        })()}
                        {(() => {
                          const aiMeta = getAiActBadgeMeta(entry.latest_ai_act_assessment);
                          return aiMeta ? (
                            <StatusBadge tone={aiMeta.tone}>{aiMeta.label}</StatusBadge>
                          ) : null;
                        })()}
                        {entry.latest_dpia_full?.prior_consultation_art36_required && (
                          <span className="inline-flex items-center gap-1">
                            <LegalArticleTag
                              framework="RGPD"
                              reference="Art. 36"
                              label="Art. 36"
                              className="rounded border border-red-600/40 bg-red-500/10 px-1.5 py-0.5 text-[10px] font-medium text-red-700 dark:border-red-400/45 dark:text-red-300"
                            />
                            <AlertGuidePopover guideId="art36" />
                          </span>
                        )}
                        {entry.uses_legitimate_interest &&
                          (!entry.latest_lia ||
                            entry.latest_lia.outcome === "lia_failed_rely_on_other_basis") && (
                            <span className="inline-flex items-center gap-1">
                              <StatusBadge tone="warning">LIA pend.</StatusBadge>
                              <AlertGuidePopover guideId="lia_pending" />
                            </span>
                          )}
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      {activity.dpo_validated ? (
                        <StatusBadge tone="accent">Validado</StatusBadge>
                      ) : (
                        <StatusBadge tone="neutral">Pendiente</StatusBadge>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center justify-end gap-1">
                        {confirming ? (
                          <>
                            <button
                              type="button"
                              disabled={deletingId === activity.id}
                              onClick={() => handleConfirmDelete(activity.id)}
                              className="cursor-pointer rounded border border-[var(--critical)] bg-[var(--critical)] px-2 py-1 text-[11px] font-medium text-white disabled:opacity-50"
                            >
                              {deletingId === activity.id ? "..." : "Confirmar"}
                            </button>
                            <button
                              type="button"
                              onClick={() => setConfirmDeleteId(null)}
                              className="cursor-pointer rounded border border-[var(--border)] px-2 py-1 text-[11px] text-[var(--text-secondary)] hover:bg-[var(--bg)]"
                            >
                              Cancelar
                            </button>
                          </>
                        ) : (
                          <>
                            <Tooltip label="Ver">
                              <button
                                type="button"
                                onClick={() => onAudit(activity.id)}
                                aria-label={`Auditar ${activity.id}`}
                                className="inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded border border-[var(--border)] text-[var(--text-primary)] hover:bg-[var(--bg)]"
                              >
                                <Eye size={14} aria-hidden="true" />
                              </button>
                            </Tooltip>
                            <Tooltip label="Editar">
                              <button
                                type="button"
                                onClick={() => onEdit(entry)}
                                aria-label={`Editar ${activity.id}`}
                                className="inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded border border-[var(--border)] text-[var(--text-primary)] hover:bg-[var(--bg)]"
                              >
                                <PencilSimple size={14} aria-hidden="true" />
                              </button>
                            </Tooltip>
                            <Tooltip label="Eliminar" align="right">
                              <button
                                type="button"
                                onClick={() => setConfirmDeleteId(activity.id)}
                                aria-label={`Eliminar ${activity.id}`}
                                className="inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded border border-[var(--border)] text-[var(--text-secondary)] hover:border-[var(--critical)] hover:text-[var(--critical)]"
                              >
                                <Trash size={14} aria-hidden="true" />
                              </button>
                            </Tooltip>
                          </>
                        )}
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
  );
}
