import { useCallback, useEffect, useMemo, useState } from "react";
import { ArrowClockwise, Table, TreeStructure, Warning } from "@phosphor-icons/react";

import {
  deleteDsarRequest,
  getPrivacyOpsAnalytics,
  listDsarRequests,
  upsertDsarRequest,
} from "./api/dsarClient";
import { deleteIncident, listIncidents, upsertIncident } from "./api/incidentsClient";
import { getLineageGraph } from "./api/lineageClient";
import {
  deleteActivity,
  downloadRatExport,
  getControls,
  getHealth,
  listActivities,
  upsertActivity,
} from "./api/ratClient";
import { listScans } from "./api/shadowClient";
import {
  deleteVendor,
  listVendors,
  upsertVendor,
} from "./api/vendorsClient";
import {
  activateWorkspace,
  createWorkspace,
  downloadWorkspaceBackup,
  listWorkspaces,
  restoreWorkspaceBackup,
  shutdownLocalServer,
} from "./api/workspacesClient";
import { ActivitiesTable } from "./components/ActivitiesTable";
import { ActivityDetailDrawer } from "./components/ActivityDetailDrawer";
import { ActivityFormModal } from "./components/ActivityFormModal";
import { DataLineageMap } from "./components/DataLineageMap";
import { DsarDetailDrawer } from "./components/DsarDetailDrawer";
import { DsarFormModal } from "./components/DsarFormModal";
import { DsarPanel } from "./components/DsarPanel";
import { HeaderBar, type WorkspaceTab } from "./components/HeaderBar";
import { IncidentDetailDrawer } from "./components/IncidentDetailDrawer";
import { IncidentFormModal } from "./components/IncidentFormModal";
import { IncidentsPanel } from "./components/IncidentsPanel";
import { KpiStrip } from "./components/KpiStrip";
import { ShadowDataPanel } from "./components/ShadowDataPanel";
import { ShadowScanDrawer } from "./components/ShadowScanDrawer";
import { VendorDetailDrawer } from "./components/VendorDetailDrawer";
import { VendorFormModal } from "./components/VendorFormModal";
import { VendorsPanel } from "./components/VendorsPanel";
import { useTheme } from "./hooks/useTheme";
import type { DSARRequest, EvaluatedDSAR, PrivacyOpsExecutiveKPIs } from "./types/dsar";
import type { EvaluatedIncident, SecurityIncidentTicket } from "./types/incidents";
import type { LineageGraph } from "./types/lineage";
import type {
  EvaluatedActivity,
  ExportFormat,
  HealthResponse,
  TechnicalControl,
  TreatmentActivity,
} from "./types/rat";
import type { ShadowDataScanRecord } from "./types/shadow";
import type { EvaluatedVendor, VendorProcessor } from "./types/vendors";
import type { WorkspaceInfo } from "./types/workspaces";
import { computeRatKpis, filterActivities, type ActivityFilters } from "./utils/metrics";
import { buildRatDraftFromScan } from "./utils/shadowMetrics";

export default function App() {
  const { theme, toggleTheme } = useTheme();

  const [activeTab, setActiveTab] = useState<WorkspaceTab>("rat");
  const [ratViewMode, setRatViewMode] = useState<"table" | "lineage">("table");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [controls, setControls] = useState<Record<string, TechnicalControl>>({});
  const [entries, setEntries] = useState<EvaluatedActivity[]>([]);
  const [lineageGraph, setLineageGraph] = useState<LineageGraph | null>(null);
  const [scans, setScans] = useState<ShadowDataScanRecord[]>([]);
  const [incidents, setIncidents] = useState<EvaluatedIncident[]>([]);
  const [dsarRequests, setDsarRequests] = useState<EvaluatedDSAR[]>([]);
  const [analytics, setAnalytics] = useState<PrivacyOpsExecutiveKPIs | null>(null);
  const [vendors, setVendors] = useState<EvaluatedVendor[]>([]);
  const [activeWorkspace, setActiveWorkspace] = useState("demo");
  const [workspaces, setWorkspaces] = useState<WorkspaceInfo[]>([]);
  const [rulesVersion, setRulesVersion] = useState("1.0.0");
  const [loading, setLoading] = useState(true);
  const [connectionError, setConnectionError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [exportingFormat, setExportingFormat] = useState<ExportFormat | null>(null);

  const [filters, setFilters] = useState<ActivityFilters>({
    search: "",
    department: "ALL",
    status: "all",
  });

  const [selectedActivityId, setSelectedActivityId] = useState<string | null>(null);
  const [selectedScan, setSelectedScan] = useState<ShadowDataScanRecord | null>(null);
  const [selectedIncidentId, setSelectedIncidentId] = useState<string | null>(null);
  const [selectedDsarId, setSelectedDsarId] = useState<string | null>(null);
  const [selectedVendorId, setSelectedVendorId] = useState<string | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const [editingActivity, setEditingActivity] = useState<TreatmentActivity | null>(null);
  const [draftActivity, setDraftActivity] = useState<Partial<TreatmentActivity> | null>(null);
  const [incidentModalOpen, setIncidentModalOpen] = useState(false);
  const [editingIncident, setEditingIncident] = useState<SecurityIncidentTicket | null>(null);
  const [dsarModalOpen, setDsarModalOpen] = useState(false);
  const [editingDsar, setEditingDsar] = useState<DSARRequest | null>(null);
  const [vendorModalOpen, setVendorModalOpen] = useState(false);
  const [editingVendor, setEditingVendor] = useState<VendorProcessor | null>(null);

  const showNotice = useCallback((message: string) => {
    setNotice(message);
    window.setTimeout(() => {
      setNotice((current) => (current === message ? null : current));
    }, 3500);
  }, []);

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setConnectionError(null);
    try {
      const [
        healthRes,
        controlsRes,
        activitiesRes,
        scansRes,
        incidentsRes,
        dsarRes,
        analyticsRes,
        workspacesRes,
        vendorsRes,
        lineageRes,
      ] = await Promise.all([
        getHealth(),
        getControls(),
        listActivities(),
        listScans(),
        listIncidents(),
        listDsarRequests(),
        getPrivacyOpsAnalytics(),
        listWorkspaces(),
        listVendors(),
        getLineageGraph(),
      ]);
      setHealth(healthRes);
      setControls(controlsRes);
      setEntries(activitiesRes.data);
      setLineageGraph(lineageRes.data);
      setScans(scansRes.data);
      setIncidents(incidentsRes.data);
      setDsarRequests(dsarRes.data);
      setAnalytics(analyticsRes.data);
      setActiveWorkspace(workspacesRes.active_workspace);
      setWorkspaces(workspacesRes.workspaces);
      setVendors(vendorsRes.data);
      setRulesVersion(activitiesRes.rules_version);
    } catch {
      setHealth(null);
      setConnectionError(
        "No se pudo conectar con la API local en http://127.0.0.1:8000. Arranca el backend con uvicorn backend.main:app --reload.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadWorkspace();
  }, [loadWorkspace]);

  const departments = useMemo(() => {
    return [...new Set(entries.map((e) => e.activity.department))].sort((a, b) =>
      a.localeCompare(b, "es"),
    );
  }, [entries]);

  const kpis = useMemo(() => computeRatKpis(entries), [entries]);
  const filteredEntries = useMemo(() => filterActivities(entries, filters), [entries, filters]);

  const handleSaveActivity = async (activity: TreatmentActivity) => {
    await upsertActivity(activity);
    setDraftActivity(null);
    await loadWorkspace();
    showNotice(`Tratamiento ${activity.id} guardado correctamente.`);
  };

  const handleDeleteActivity = async (activityId: string) => {
    await deleteActivity(activityId);
    if (selectedActivityId === activityId) {
      setSelectedActivityId(null);
    }
    await loadWorkspace();
    showNotice(`Tratamiento ${activityId} eliminado.`);
  };

  const handleSaveIncident = async (ticket: SecurityIncidentTicket) => {
    await upsertIncident(ticket);
    await loadWorkspace();
    showNotice(`Ticket ${ticket.incident_id} guardado y evaluado.`);
  };

  const handleDeleteIncident = async (incidentId: string) => {
    await deleteIncident(incidentId);
    if (selectedIncidentId === incidentId) {
      setSelectedIncidentId(null);
    }
    await loadWorkspace();
    showNotice(`Ticket ${incidentId} eliminado.`);
  };

  const handleSaveDsar = async (request: DSARRequest) => {
    await upsertDsarRequest(request);
    await loadWorkspace();
    showNotice(`Solicitud ${request.request_id} guardada y evaluada.`);
  };

  const handleDeleteDsar = async (requestId: string) => {
    await deleteDsarRequest(requestId);
    if (selectedDsarId === requestId) {
      setSelectedDsarId(null);
    }
    await loadWorkspace();
    showNotice(`Solicitud ${requestId} eliminada.`);
  };

  const handleSaveVendor = async (vendor: VendorProcessor, isEditing: boolean) => {
    await upsertVendor(vendor, isEditing);
    await loadWorkspace();
    showNotice(`Encargado ${vendor.id} guardado y evaluado.`);
  };

  const handleDeleteVendor = async (vendorId: string) => {
    await deleteVendor(vendorId);
    if (selectedVendorId === vendorId) {
      setSelectedVendorId(null);
    }
    await loadWorkspace();
    showNotice(`Encargado ${vendorId} eliminado.`);
  };

  const handleExport = async (format: ExportFormat) => {
    setExportingFormat(format);
    try {
      await downloadRatExport(format);
      showNotice(`Exportación RAT (${format.toUpperCase()}) descargada.`);
    } catch (err) {
      setConnectionError(
        err instanceof Error ? err.message : "No se pudo exportar el RAT oficial.",
      );
    } finally {
      setExportingFormat(null);
    }
  };

  const handleCreateDraftFromScan = (scan: ShadowDataScanRecord) => {
    const draft = buildRatDraftFromScan(scan);
    setSelectedScan(null);
    setEditingActivity(null);
    setDraftActivity(draft);
    setFormOpen(true);
  };

  const resetDrawers = () => {
    setSelectedActivityId(null);
    setSelectedScan(null);
    setSelectedIncidentId(null);
    setSelectedDsarId(null);
    setSelectedVendorId(null);
  };

  const handleShutdownServer = async () => {
    await shutdownLocalServer();
    setHealth(null);
    setConnectionError("Servidor local detenido. Ya puedes cerrar esta ventana.");
  };

  const handleSwitchWorkspace = async (name: string) => {
    await activateWorkspace(name);
    resetDrawers();
    await loadWorkspace();
    showNotice(`Workspace "${name}" activado.`);
  };

  const handleCreateWorkspace = async (name: string) => {
    await createWorkspace(name);
    await activateWorkspace(name);
    resetDrawers();
    await loadWorkspace();
    showNotice(`Workspace "${name}" creado y activado.`);
  };

  const handleDownloadWorkspaceBackup = async (name: string) => {
    await downloadWorkspaceBackup(name);
    showNotice(`Backup SQLite de "${name}" descargado.`);
  };

  const handleRestoreWorkspaceBackup = async (name: string, file: File) => {
    await restoreWorkspaceBackup(name, file);
    resetDrawers();
    await loadWorkspace();
    showNotice(`Backup restaurado correctamente en "${name}".`);
  };

  const connected = health !== null && connectionError === null;

  return (
    <div className="min-h-screen bg-[var(--bg)] text-[var(--text-primary)]">
      <HeaderBar
        health={health}
        connected={connected}
        theme={theme}
        activeTab={activeTab}
        exportingFormat={exportingFormat}
        activeWorkspace={activeWorkspace}
        workspaces={workspaces}
        onSwitchWorkspace={handleSwitchWorkspace}
        onCreateWorkspace={handleCreateWorkspace}
        onDownloadWorkspaceBackup={handleDownloadWorkspaceBackup}
        onRestoreWorkspaceBackup={handleRestoreWorkspaceBackup}
        onShutdownServer={handleShutdownServer}
        onTabChange={setActiveTab}
        onToggleTheme={toggleTheme}
        onCreateNew={() => {
          setEditingActivity(null);
          setDraftActivity(null);
          setFormOpen(true);
        }}
        onCreateIncident={() => {
          setEditingIncident(null);
          setIncidentModalOpen(true);
        }}
        onCreateDsar={() => {
          setEditingDsar(null);
          setDsarModalOpen(true);
        }}
        onCreateVendor={() => {
          setEditingVendor(null);
          setVendorModalOpen(true);
        }}
        onExport={handleExport}
      />

      <main className="mx-auto max-w-7xl space-y-5 px-4 py-6 sm:px-6">
        {connectionError && (
          <div className="flex flex-col gap-3 rounded border border-[var(--critical)]/40 bg-[var(--critical)]/10 p-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-start gap-2.5 text-xs text-[var(--critical)]">
              <Warning size={18} className="mt-0.5 shrink-0" aria-hidden="true" />
              <div>
                <p className="font-medium">Error de conexión local</p>
                <p className="mt-0.5">{connectionError}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => void loadWorkspace()}
              className="inline-flex shrink-0 cursor-pointer items-center gap-1.5 rounded border border-[var(--critical)]/40 bg-[var(--surface)] px-3 py-1.5 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--bg)]"
            >
              <ArrowClockwise size={14} aria-hidden="true" />
              Reintentar
            </button>
          </div>
        )}

        {notice && (
          <div
            role="status"
            className="rounded border border-[var(--ok)]/40 bg-[var(--ok)]/10 px-4 py-2 text-xs font-medium text-[var(--ok)]"
          >
            {notice}
          </div>
        )}

        {activeTab === "rat" ? (
          <>
            <KpiStrip kpis={kpis} loading={loading} />
            <div className="flex items-center justify-between gap-2">
              <div
                className="inline-flex rounded border border-[var(--border)] bg-[var(--surface)] p-0.5 text-xs"
                role="group"
                aria-label="Modo de vista RAT Vivo"
              >
                <button
                  type="button"
                  onClick={() => setRatViewMode("table")}
                  className={`inline-flex cursor-pointer items-center gap-1.5 rounded px-2.5 py-1 font-medium transition-colors ${
                    ratViewMode === "table"
                      ? "bg-[var(--text-primary)] text-[var(--surface)]"
                      : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                  }`}
                >
                  <Table size={14} aria-hidden="true" />
                  Tabla
                </button>
                <button
                  type="button"
                  onClick={() => setRatViewMode("lineage")}
                  className={`inline-flex cursor-pointer items-center gap-1.5 rounded px-2.5 py-1 font-medium transition-colors ${
                    ratViewMode === "lineage"
                      ? "bg-[var(--text-primary)] text-[var(--surface)]"
                      : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                  }`}
                >
                  <TreeStructure size={14} aria-hidden="true" />
                  Mapa de Flujos
                </button>
              </div>
            </div>
            {ratViewMode === "table" ? (
              <ActivitiesTable
                entries={filteredEntries}
                totalCount={entries.length}
                departments={departments}
                filters={filters}
                loading={loading}
                onFiltersChange={setFilters}
                onAudit={(id) => setSelectedActivityId(id)}
                onEdit={(entry) => {
                  setDraftActivity(null);
                  setEditingActivity(entry.activity);
                  setFormOpen(true);
                }}
                onDelete={handleDeleteActivity}
                onCreateNew={() => {
                  setEditingActivity(null);
                  setDraftActivity(null);
                  setFormOpen(true);
                }}
              />
            ) : (
              <DataLineageMap
                graph={lineageGraph}
                loading={loading}
                darkMode={theme === "dark"}
                onInspectRat={(id) => setSelectedActivityId(id)}
                onInspectVendor={(id) => setSelectedVendorId(id)}
              />
            )}
          </>
        ) : activeTab === "shadow" ? (
          <ShadowDataPanel
            scans={scans}
            ratEntries={entries}
            loading={loading}
            connected={connected}
            onScanCompleted={async (record) => {
              await loadWorkspace();
              setSelectedScan(record);
              showNotice(`Escaneo ${record.scan_id} completado (${record.shadow_findings.length} hallazgos).`);
            }}
            onInspectScan={(scan) => setSelectedScan(scan)}
          />
        ) : activeTab === "incidents" ? (
          <IncidentsPanel
            incidents={incidents}
            loading={loading}
            onInspect={(id) => setSelectedIncidentId(id)}
            onEdit={(item) => {
              setEditingIncident(item.ticket);
              setIncidentModalOpen(true);
            }}
            onDelete={handleDeleteIncident}
            onCreateNew={() => {
              setEditingIncident(null);
              setIncidentModalOpen(true);
            }}
          />
        ) : activeTab === "dsar" ? (
          <DsarPanel
            requests={dsarRequests}
            analytics={analytics}
            loading={loading}
            onInspect={(id) => setSelectedDsarId(id)}
            onEdit={(item) => {
              setEditingDsar(item.request);
              setDsarModalOpen(true);
            }}
            onDelete={handleDeleteDsar}
            onCreateNew={() => {
              setEditingDsar(null);
              setDsarModalOpen(true);
            }}
          />
        ) : (
          <VendorsPanel
            vendors={vendors}
            loading={loading}
            onInspect={(id) => setSelectedVendorId(id)}
            onEdit={(item) => {
              setEditingVendor(item.vendor);
              setVendorModalOpen(true);
            }}
            onDelete={handleDeleteVendor}
            onCreateNew={() => {
              setEditingVendor(null);
              setVendorModalOpen(true);
            }}
          />
        )}
      </main>

      <footer className="mx-auto max-w-7xl px-4 py-4 text-[11px] text-[var(--text-secondary)] sm:px-6">
        <div className="flex flex-col gap-1 border-t border-[var(--border)] pt-3 sm:flex-row sm:items-center sm:justify-between">
          <span>Motor determinista local-first · Reglas RAT v{rulesVersion}</span>
          <span>Las señales técnicas y plazos requieren validación humana del DPO/CISO.</span>
        </div>
      </footer>

      <ActivityDetailDrawer
        activityId={selectedActivityId}
        controlsCatalog={controls}
        rulesVersion={rulesVersion}
        onClose={() => setSelectedActivityId(null)}
        onReviewAdded={async () => {
          await loadWorkspace();
          showNotice("Revisión DPO registrada en el histórico append-only.");
        }}
      />

      <ShadowScanDrawer
        scan={selectedScan}
        onClose={() => setSelectedScan(null)}
        onUpdated={async (updated) => {
          setSelectedScan(updated);
          await loadWorkspace();
          showNotice(`Disposición DPO guardada para ${updated.scan_id}.`);
        }}
        onCreateRatDraft={handleCreateDraftFromScan}
      />

      <IncidentDetailDrawer
        incidentId={selectedIncidentId}
        onClose={() => setSelectedIncidentId(null)}
        onDecisionAdded={async () => {
          await loadWorkspace();
          showNotice("Decisión SOC / DPO registrada en el histórico append-only.");
        }}
      />

      <ActivityFormModal
        open={formOpen}
        editingActivity={editingActivity}
        draftActivity={draftActivity}
        controlsCatalog={controls}
        onClose={() => {
          setFormOpen(false);
          setDraftActivity(null);
        }}
        onSave={handleSaveActivity}
      />

      <IncidentFormModal
        open={incidentModalOpen}
        editingTicket={editingIncident}
        ratEntries={entries}
        onClose={() => setIncidentModalOpen(false)}
        onSave={handleSaveIncident}
      />

      <DsarDetailDrawer
        requestId={selectedDsarId}
        onClose={() => setSelectedDsarId(null)}
        onEventAdded={async () => {
          await loadWorkspace();
          showNotice("Evento DSAR registrado en el histórico append-only.");
        }}
      />

      <DsarFormModal
        open={dsarModalOpen}
        editingRequest={editingDsar}
        ratEntries={entries}
        onClose={() => setDsarModalOpen(false)}
        onSave={handleSaveDsar}
      />

      <VendorDetailDrawer
        vendorId={selectedVendorId}
        onClose={() => setSelectedVendorId(null)}
        onEventAdded={async () => {
          await loadWorkspace();
          showNotice("Evento de evaluación registrado en el histórico append-only.");
        }}
        onTiaUpdated={async () => {
          await loadWorkspace();
          showNotice("Evaluación TIA registrada en el expediente del encargado.");
        }}
      />

      <VendorFormModal
        open={vendorModalOpen}
        editingVendor={editingVendor}
        ratEntries={entries}
        onClose={() => setVendorModalOpen(false)}
        onSave={handleSaveVendor}
      />
    </div>
  );
}
