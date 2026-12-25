import { useMemo, useState } from "react";
import { DownloadSimple, Lightbulb, Plus } from "@phosphor-icons/react";

import { downloadCapaExport } from "../api/capaClient";
import type {
  CAPAAction,
  CAPAActionCreate,
  CAPASeverity,
  CAPAStatus,
  CAPASuggestion,
} from "../types/capa";
import { StatusBadge } from "./StatusBadge";

interface CapaPanelProps {
  actions: CAPAAction[];
  suggestions: CAPASuggestion[];
  loading: boolean;
  onCreateFromSuggestion: (payload: CAPAActionCreate) => Promise<void>;
  onQuickStatus: (capaId: string, status: CAPAStatus) => Promise<void>;
  onEdit: (action: CAPAAction) => void;
}

const SEVERITY_LABEL: Record<CAPASeverity, string> = {
  critical: "Crítica",
  high: "Alta",
  medium: "Media",
  low: "Baja",
};

const SEVERITY_TONE: Record<CAPASeverity, "critical" | "warning" | "neutral" | "ok"> = {
  critical: "critical",
  high: "warning",
  medium: "neutral",
  low: "ok",
};

const STATUS_LABEL: Record<CAPAStatus, string> = {
  open: "Abierta",
  in_progress: "En curso",
  verified_closed: "Cerrada",
};

const STATUS_TONE: Record<CAPAStatus, "critical" | "warning" | "ok"> = {
  open: "warning",
  in_progress: "critical",
  verified_closed: "ok",
};

function isOverdue(action: CAPAAction): boolean {
  if (action.status === "verified_closed" || !action.due_date_utc) {
    return false;
  }
  const due = new Date(action.due_date_utc);
  return !Number.isNaN(due.getTime()) && due.getTime() < Date.now();
}

export function CapaPanel({
  actions,
  suggestions,
  loading,
  onCreateFromSuggestion,
  onQuickStatus,
  onEdit,
}: CapaPanelProps) {
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [severityFilter, setSeverityFilter] = useState<string>("");
  const [moduleFilter, setModuleFilter] = useState<string>("");
  const [query, setQuery] = useState("");
  const [busyId, setBusyId] = useState<string | null>(null);
  const [exporting, setExporting] = useState<string | null>(null);

  const counts = useMemo(() => {
    let open = 0;
    let inProgress = 0;
    let overdue = 0;
    let closed = 0;
    for (const a of actions) {
      if (a.status === "open") open += 1;
      else if (a.status === "in_progress") inProgress += 1;
      else if (a.status === "verified_closed") closed += 1;
      if (isOverdue(a)) overdue += 1;
    }
    return { open, inProgress, overdue, closed };
  }, [actions]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return actions.filter((a) => {
      if (statusFilter && a.status !== statusFilter) return false;
      if (severityFilter && a.severity !== severityFilter) return false;
      if (moduleFilter && a.source_module !== moduleFilter) return false;
      if (
        q &&
        !`${a.capa_id} ${a.title} ${a.source_entity_id} ${a.owner_role}`.toLowerCase().includes(q)
      ) {
        return false;
      }
      return true;
    });
  }, [actions, statusFilter, severityFilter, moduleFilter, query]);

  const handleExport = async (format: "csv" | "pdf") => {
    setExporting(format);
    try {
      await downloadCapaExport(format);
    } finally {
      setExporting(null);
    }
  };

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <div className="rounded border border-[var(--border)] bg-[var(--surface)] p-3">
          <p className="text-[11px] font-medium text-[var(--text-secondary)]">Abiertas</p>
          <p className="mt-1 font-heading text-xl font-bold tabular-nums text-[var(--text-primary)]">
            {counts.open}
          </p>
        </div>
        <div className="rounded border border-[var(--border)] bg-[var(--surface)] p-3">
          <p className="text-[11px] font-medium text-[var(--text-secondary)]">En curso</p>
          <p className="mt-1 font-heading text-xl font-bold tabular-nums text-[var(--text-primary)]">
            {counts.inProgress}
          </p>
        </div>
        <div className="rounded border border-[var(--border)] bg-[var(--surface)] p-3">
          <p className="text-[11px] font-medium text-[var(--text-secondary)]">Vencidas</p>
          <p className="mt-1 font-heading text-xl font-bold tabular-nums text-[var(--critical)]">
            {counts.overdue}
          </p>
        </div>
        <div className="rounded border border-[var(--border)] bg-[var(--surface)] p-3">
          <p className="text-[11px] font-medium text-[var(--text-secondary)]">Verificadas</p>
          <p className="mt-1 font-heading text-xl font-bold tabular-nums text-[var(--text-primary)]">
            {counts.closed}
          </p>
        </div>
      </div>

      {suggestions.length > 0 && (
        <section className="rounded border border-[var(--border)] bg-[var(--surface)] p-3">
          <div className="mb-2 flex items-center justify-between gap-2">
            <div className="flex items-center gap-1.5">
              <Lightbulb size={15} className="text-[var(--warning)]" aria-hidden="true" />
              <h2 className="font-heading text-xs font-bold text-[var(--text-primary)]">
                Acciones sugeridas desde alertas ({suggestions.length})
              </h2>
            </div>
            <span className="text-[11px] text-[var(--text-secondary)]">
              Deduplicadas contra CAPAs activas
            </span>
          </div>
          <div className="divide-y divide-[var(--border)]">
            {suggestions.map((sug) => {
              const key = `${sug.source_module}:${sug.source_entity_id}`;
              return (
                <div
                  key={key}
                  className="flex flex-wrap items-center justify-between gap-2 py-2 text-xs"
                >
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2">
                      <StatusBadge tone={SEVERITY_TONE[sug.severity]}>
                        {SEVERITY_LABEL[sug.severity]}
                      </StatusBadge>
                      <span className="font-mono text-[11px] text-[var(--text-secondary)]">
                        {sug.source_module} / {sug.source_entity_id}
                      </span>
                    </div>
                    <p className="mt-0.5 font-medium text-[var(--text-primary)]">{sug.title}</p>
                  </div>
                  <button
                    type="button"
                    disabled={busyId === key}
                    onClick={() => {
                      setBusyId(key);
                      void onCreateFromSuggestion({
                        title: sug.title,
                        description: sug.description,
                        source_module: sug.source_module,
                        source_entity_id: sug.source_entity_id,
                        severity: sug.severity,
                        owner_role: sug.owner_role,
                      }).finally(() => setBusyId(null));
                    }}
                    className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-2.5 py-1 text-[11px] font-medium whitespace-nowrap text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
                  >
                    <Plus size={12} weight="bold" aria-hidden="true" />
                    {busyId === key ? "Creando..." : "Crear CAPA en 1 clic"}
                  </button>
                </div>
              );
            })}
          </div>
        </section>
      )}

      <section className="rounded border border-[var(--border)] bg-[var(--surface)]">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border)] p-3">
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Buscar CAPA, entidad o rol..."
              className="w-48 rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1 text-xs text-[var(--text-primary)]"
            />
            <select
              aria-label="Filtrar por estado"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-xs text-[var(--text-primary)]"
            >
              <option value="">Todos los estados</option>
              <option value="open">Abierta</option>
              <option value="in_progress">En curso</option>
              <option value="verified_closed">Cerrada</option>
            </select>
            <select
              aria-label="Filtrar por severidad"
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
              className="rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-xs text-[var(--text-primary)]"
            >
              <option value="">Todas las severidades</option>
              <option value="critical">Crítica</option>
              <option value="high">Alta</option>
              <option value="medium">Media</option>
              <option value="low">Baja</option>
            </select>
            <select
              aria-label="Filtrar por módulo"
              value={moduleFilter}
              onChange={(e) => setModuleFilter(e.target.value)}
              className="rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-xs text-[var(--text-primary)]"
            >
              <option value="">Todos los módulos</option>
              <option value="rat">RAT</option>
              <option value="dpia">EIPD</option>
              <option value="lia">LIA (6.1.f)</option>
              <option value="toms">TOMs (Art. 32)</option>
              <option value="ai_act">EU AI Act</option>
              <option value="vendors">Proveedores</option>
              <option value="tia">TIA</option>
              <option value="nis2">NIS2</option>
              <option value="incidents">Incidentes</option>
              <option value="dsar">DSAR</option>
              <option value="retention">Retención Art. 32</option>
              <option value="training">Formación Art. 39</option>
              <option value="manual">Manual</option>
            </select>
          </div>
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              disabled={exporting !== null}
              onClick={() => void handleExport("csv")}
              className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--surface)] disabled:opacity-50"
            >
              <DownloadSimple size={13} aria-hidden="true" />
              CSV
            </button>
            <button
              type="button"
              disabled={exporting !== null}
              onClick={() => void handleExport("pdf")}
              className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--surface)] disabled:opacity-50"
            >
              <DownloadSimple size={13} aria-hidden="true" />
              PDF
            </button>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[var(--border)] bg-[var(--bg)] text-[11px] uppercase tracking-wider text-[var(--text-secondary)]">
              <tr>
                <th className="px-3 py-2 font-semibold">ID</th>
                <th className="px-3 py-2 font-semibold">Acción</th>
                <th className="px-3 py-2 font-semibold">Origen</th>
                <th className="px-3 py-2 font-semibold">Severidad</th>
                <th className="px-3 py-2 font-semibold">Estado</th>
                <th className="px-3 py-2 font-semibold">Rol</th>
                <th className="px-3 py-2 font-semibold">Vencimiento</th>
                <th className="px-3 py-2 text-right font-semibold">Acciones</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border)]">
              {loading ? (
                <tr>
                  <td colSpan={8} className="px-3 py-6 text-center text-[var(--text-secondary)]">
                    Cargando planes de acción CAPA...
                  </td>
                </tr>
              ) : filtered.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-3 py-6 text-center text-[var(--text-secondary)]">
                    No hay acciones CAPA que coincidan con el filtro.
                  </td>
                </tr>
              ) : (
                filtered.map((action) => {
                  const overdue = isOverdue(action);
                  return (
                    <tr key={action.capa_id} className="hover:bg-[var(--bg)]/60">
                      <td className="whitespace-nowrap px-3 py-2 font-mono font-medium tabular-nums text-[var(--text-primary)]">
                        {action.capa_id}
                      </td>
                      <td className="max-w-xs px-3 py-2 text-[var(--text-primary)]">
                        <p className="font-medium">{action.title}</p>
                        {action.evidence_note && (
                          <p className="truncate text-[11px] text-[var(--text-secondary)]">
                            {action.evidence_note}
                          </p>
                        )}
                      </td>
                      <td className="whitespace-nowrap px-3 py-2 font-mono text-[11px] text-[var(--text-secondary)]">
                        {action.source_module} / {action.source_entity_id}
                      </td>
                      <td className="whitespace-nowrap px-3 py-2">
                        <StatusBadge tone={SEVERITY_TONE[action.severity]}>
                          {SEVERITY_LABEL[action.severity]}
                        </StatusBadge>
                      </td>
                      <td className="whitespace-nowrap px-3 py-2">
                        <StatusBadge tone={STATUS_TONE[action.status]}>
                          {STATUS_LABEL[action.status]}
                        </StatusBadge>
                      </td>
                      <td className="whitespace-nowrap px-3 py-2 text-[var(--text-secondary)]">
                        {action.owner_role}
                      </td>
                      <td
                        className={`whitespace-nowrap px-3 py-2 font-mono tabular-nums ${
                          overdue ? "font-semibold text-[var(--critical)]" : "text-[var(--text-secondary)]"
                        }`}
                      >
                        {action.due_date_utc ? action.due_date_utc.slice(0, 10) : "—"}
                        {overdue ? " (Venc.)" : ""}
                      </td>
                      <td className="whitespace-nowrap px-3 py-2 text-right">
                        <div className="inline-flex items-center gap-1">
                          {action.status !== "verified_closed" && (
                            <button
                              type="button"
                              onClick={() =>
                                void onQuickStatus(
                                  action.capa_id,
                                  action.status === "open" ? "in_progress" : "verified_closed",
                                )
                              }
                              className="cursor-pointer rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-0.5 text-[11px] font-medium text-[var(--text-primary)] hover:bg-[var(--surface)]"
                            >
                              {action.status === "open" ? "Iniciar" : "Cerrar"}
                            </button>
                          )}
                          <button
                            type="button"
                            onClick={() => onEdit(action)}
                            className="cursor-pointer rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-0.5 text-[11px] font-medium text-[var(--text-primary)] hover:bg-[var(--surface)]"
                          >
                            Editar
                          </button>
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
