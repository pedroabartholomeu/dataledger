import { useCallback, useEffect, useMemo, useState } from "react";
import { ArrowClockwise, Warning } from "@phosphor-icons/react";

import {
  AUTH_LOCKED_EVENT,
  getAuthStatus,
  lockLocalAuth,
  type AuthStatus,
} from "./api/authClient";
import {
  createCapaAction,
  fetchCapaActions,
  fetchSuggestedCapaActions,
  updateCapaAction,
} from "./api/capaClient";
import {
  deleteDsarRequest,
  getPrivacyOpsAnalytics,
  listDsarRequests,
  upsertDsarRequest,
} from "./api/dsarClient";
import { deleteIncident, listIncidents, upsertIncident } from "./api/incidentsClient";
import {
  downloadAepdDossierZip,
  fetchLedgerEvents,
  verifyLedgerChain,
} from "./api/ledgerClient";
import { getLineageGraph } from "./api/lineageClient";
import { listDpoOpinions } from "./api/opinionsClient";
import {
  deleteActivity,
  downloadRatExport,
  getControls,
  getHealth,
  listActivities,
  upsertActivity,
} from "./api/ratClient";
import {
  emitRetentionCertificate,
  listRetentionSchedules,
  saveRetentionSchedule,
} from "./api/retentionClient";
import { listScans } from "./api/shadowClient";
import { downloadRadarIcs } from "./api/productivityClient";
import {
  createTrainingSession,
  listTrainingSessions,
  updateTrainingSession,
} from "./api/trainingClient";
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
import { AppShell } from "./components/AppShell";
import { AuditEvidencesView } from "./components/AuditEvidencesView";
import { AuditLedgerPanel } from "./components/AuditLedgerPanel";
import { AuthLockScreen } from "./components/AuthLockScreen";
import { CapaFormModal, type CapaFormPrefill } from "./components/CapaFormModal";
import { CapaPanel } from "./components/CapaPanel";
import {
  CommandPalette,
  type PaletteActionItem,
  type PaletteRecordItem,
} from "./components/CommandPalette";
import { CrosswalkPanel } from "./components/CrosswalkPanel";
import { CsvImportModal } from "./components/CsvImportModal";
import { DataLineageMap } from "./components/DataLineageMap";
import { DpoOpinionsPanel } from "./components/DpoOpinionsPanel";
import { DsarDetailDrawer } from "./components/DsarDetailDrawer";
import { DsarFormModal } from "./components/DsarFormModal";
import { DsarPanel } from "./components/DsarPanel";
import { EvidenceVaultPanel } from "./components/EvidenceVaultPanel";
import { ExecutivePulseView } from "./components/ExecutivePulseView";
import { FineEstimatorPanel } from "./components/FineEstimatorPanel";
import { IncidentDetailDrawer } from "./components/IncidentDetailDrawer";
import { IncidentFormModal } from "./components/IncidentFormModal";
import { IncidentsPanel } from "./components/IncidentsPanel";
import { KpiStrip } from "./components/KpiStrip";
import { MultiWorkspacePanel } from "./components/MultiWorkspacePanel";
import { PrivacyGatePanel } from "./components/PrivacyGatePanel";
import { RetentionPanel } from "./components/RetentionPanel";
import { ShadowDataPanel } from "./components/ShadowDataPanel";
import { ShadowScanDrawer } from "./components/ShadowScanDrawer";
import { SidebarNav } from "./components/SidebarNav";
import { ViewSkeleton } from "./components/Skeleton";
import { StarterKitModal } from "./components/StarterKitModal";
import { TemplateLibraryModal } from "./components/TemplateLibraryModal";
import { ToastContainer, type ToastItem } from "./components/ToastContainer";
import { TopBar } from "./components/TopBar";
import { TrainingFormModal } from "./components/TrainingFormModal";
import { TrainingPanel } from "./components/TrainingPanel";
import { VendorDetailDrawer } from "./components/VendorDetailDrawer";
import { VendorFormModal } from "./components/VendorFormModal";
import { VendorsPanel } from "./components/VendorsPanel";
import { useTheme } from "./hooks/useTheme";
import type {
  CAPAAction,
  CAPAActionCreate,
  CAPAActionUpdate,
  CAPAStatus,
  CAPASuggestion,
} from "./types/capa";
import type { DSARRequest, EvaluatedDSAR, PrivacyOpsExecutiveKPIs } from "./types/dsar";
import type { EvaluatedIncident, SecurityIncidentTicket } from "./types/incidents";
import type { LedgerEvent, LedgerVerificationResult } from "./types/ledger";
import type { LineageGraph } from "./types/lineage";
import type { DPOOpinion } from "./types/opinions";
import type {
  EvaluatedActivity,
  ExportFormat,
  HealthResponse,
  TechnicalControl,
  TreatmentActivity,
} from "./types/rat";
import type { ShadowDataScanRecord } from "./types/shadow";
import type {
  TrainingItem,
  TrainingSessionCreate,
  TrainingSessionRecord,
  TrainingSessionUpdate,
} from "./types/training";
import type {
  RetentionCertificateCreate,
  RetentionScheduleInput,
  RetentionScheduleItem,
} from "./types/retention";
import type { EvaluatedVendor, VendorProcessor } from "./types/vendors";
import type { WorkspaceInfo, WorkspaceTemplateId } from "./types/workspaces";
import { computeRatKpis, filterActivities, type ActivityFilters } from "./utils/metrics";
import {
  DEFAULT_VIEW,
  readSidebarCollapsed,
  writeSidebarCollapsed,
  type AppViewId,
} from "./utils/navigation";
import { buildRatDraftFromScan } from "./utils/shadowMetrics";

export default function App() {
  const { theme, toggleTheme } = useTheme();

  const [activeView, setActiveView] = useState<AppViewId>(DEFAULT_VIEW);
  const [sidebarCollapsed, setSidebarCollapsed] = useState<boolean>(readSidebarCollapsed);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [controls, setControls] = useState<Record<string, TechnicalControl>>({});
  const [entries, setEntries] = useState<EvaluatedActivity[]>([]);
  const [lineageGraph, setLineageGraph] = useState<LineageGraph | null>(null);
  const [scans, setScans] = useState<ShadowDataScanRecord[]>([]);
  const [incidents, setIncidents] = useState<EvaluatedIncident[]>([]);
  const [dsarRequests, setDsarRequests] = useState<EvaluatedDSAR[]>([]);
  const [analytics, setAnalytics] = useState<PrivacyOpsExecutiveKPIs | null>(null);
  const [vendors, setVendors] = useState<EvaluatedVendor[]>([]);
  const [retentionItems, setRetentionItems] = useState<RetentionScheduleItem[]>([]);
  const [trainingItems, setTrainingItems] = useState<TrainingItem[]>([]);
  const [opinions, setOpinions] = useState<DPOOpinion[]>([]);
  const [opinionModalOpen, setOpinionModalOpen] = useState(false);
  const [trainingModalOpen, setTrainingModalOpen] = useState(false);
  const [editingTraining, setEditingTraining] = useState<TrainingSessionRecord | null>(null);
  const [capaActions, setCapaActions] = useState<CAPAAction[]>([]);
  const [capaSuggestions, setCapaSuggestions] = useState<CAPASuggestion[]>([]);
  const [ledgerEvents, setLedgerEvents] = useState<LedgerEvent[]>([]);
  const [ledgerTotal, setLedgerTotal] = useState(0);
  const [ledgerVerification, setLedgerVerification] = useState<LedgerVerificationResult | null>(null);
  const [ledgerModuleFilter, setLedgerModuleFilter] = useState("");
  const [ledgerQuery, setLedgerQuery] = useState("");
  const [ledgerVerifying, setLedgerVerifying] = useState(false);
  const [downloadingDossier, setDownloadingDossier] = useState(false);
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
  const [capaModalOpen, setCapaModalOpen] = useState(false);
  const [editingCapa, setEditingCapa] = useState<CAPAAction | null>(null);
  const [capaPrefill, setCapaPrefill] = useState<CapaFormPrefill | null>(null);
  const [authStatus, setAuthStatus] = useState<AuthStatus | null>(null);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [starterKitOpen, setStarterKitOpen] = useState(false);
  const [templateMode, setTemplateMode] = useState<"rat" | "vendor" | null>(null);
  const [csvImportMode, setCsvImportMode] = useState<"rat" | "vendor" | null>(null);
  const [viewSwitching, setViewSwitching] = useState(false);
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  const dismissToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const showNotice = useCallback((message: string) => {
    setNotice(message);
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    setToasts((prev) => [...prev.slice(-3), { id, message, tone: "ok" }]);
    window.setTimeout(() => {
      setNotice((current) => (current === message ? null : current));
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 3500);
  }, []);

  const handleSelectView = useCallback((nextView: AppViewId) => {
    setActiveView((prev) => {
      if (prev === nextView) return prev;
      setViewSwitching(true);
      return nextView;
    });
  }, []);

  useEffect(() => {
    if (!viewSwitching) return;
    const t = window.setTimeout(() => setViewSwitching(false), 160);
    return () => window.clearTimeout(t);
  }, [viewSwitching, activeView]);

  useEffect(() => {
    const check = () => {
      getAuthStatus()
        .then(setAuthStatus)
        .catch(() =>
          setAuthStatus({
            auth_enabled: false,
            configured: false,
            unlocked: true,
            session_timeout_minutes: 30,
          })
        );
    };
    check();
    const onLocked = () => {
      setAuthStatus((prev) => (prev ? { ...prev, unlocked: false } : prev));
    };
    window.addEventListener(AUTH_LOCKED_EVENT, onLocked);
    return () => window.removeEventListener(AUTH_LOCKED_EVENT, onLocked);
  }, []);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPaletteOpen((prev) => !prev);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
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
        capaList,
        capaSugList,
        ledgerRes,
        ledgerVer,
        retentionList,
        trainingList,
        opinionsRes,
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
        fetchCapaActions(),
        fetchSuggestedCapaActions(),
        fetchLedgerEvents({ limit: 150 }),
        verifyLedgerChain(),
        listRetentionSchedules(),
        listTrainingSessions(),
        listDpoOpinions(),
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
      setRetentionItems(retentionList);
      setTrainingItems(trainingList);
      setOpinions(opinionsRes.items);
      setCapaActions(capaList);
      setCapaSuggestions(capaSugList);
      setLedgerEvents(ledgerRes.events);
      setLedgerTotal(ledgerRes.total);
      setLedgerVerification(ledgerVer);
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
    if (authStatus?.unlocked) {
      void loadWorkspace();
    }
  }, [authStatus?.unlocked, loadWorkspace]);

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

  const handleSaveRetentionSchedule = async (
    activityId: string,
    payload: RetentionScheduleInput,
  ) => {
    await saveRetentionSchedule(activityId, payload);
    await loadWorkspace();
    showNotice(`Calendario de retención de ${activityId} guardado.`);
  };

  const handleEmitRetentionCertificate = async (
    activityId: string,
    payload: RetentionCertificateCreate,
  ): Promise<string> => {
    const cert = await emitRetentionCertificate(activityId, payload);
    await loadWorkspace();
    showNotice(`Acta ${cert.cert_id} emitida y sellada en el Libro Mayor.`);
    return cert.cert_id;
  };

  const handleCreateTraining = async (payload: TrainingSessionCreate) => {
    const item = await createTrainingSession(payload);
    await loadWorkspace();
    showNotice(`Sesión ${item.session.session_id} registrada y sellada en el Libro Mayor.`);
  };

  const handleUpdateTraining = async (sessionId: string, payload: TrainingSessionUpdate) => {
    const item = await updateTrainingSession(sessionId, payload);
    await loadWorkspace();
    showNotice(`Sesión ${item.session.session_id} actualizada.`);
  };

  const handleOpenCapaPrefill = (prefill: CapaFormPrefill) => {
    setEditingCapa(null);
    setCapaPrefill(prefill);
    setCapaModalOpen(true);
  };

  const handleCreateCapa = async (payload: CAPAActionCreate) => {
    const created = await createCapaAction(payload);
    await loadWorkspace();
    showNotice(`Acción ${created.capa_id} creada y sellada en el Libro Mayor.`);
  };

  const handleUpdateCapa = async (capaId: string, payload: CAPAActionUpdate) => {
    const updated = await updateCapaAction(capaId, payload);
    await loadWorkspace();
    showNotice(`Acción ${updated.capa_id} actualizada.`);
  };

  const handleQuickCapaStatus = async (capaId: string, status: CAPAStatus) => {
    await updateCapaAction(capaId, { status });
    await loadWorkspace();
    showNotice(`Estado de ${capaId} actualizado.`);
  };

  const handleVerifyLedger = async () => {
    setLedgerVerifying(true);
    try {
      const res = await verifyLedgerChain();
      setLedgerVerification(res);
      showNotice(
        res.status === "valid"
          ? `Cadena íntegra verificada (${res.total_events} eventos).`
          : res.status === "tampered"
            ? `Manipulación detectada en seq #${res.first_broken_seq_id ?? "?"}.`
            : "Libro Mayor sin eventos todavía.",
      );
    } finally {
      setLedgerVerifying(false);
    }
  };

  const handleDownloadDossier = async () => {
    setDownloadingDossier(true);
    try {
      await downloadAepdDossierZip();
      await loadWorkspace();
      showNotice("Dossier de Inspección AEPD (.zip) generado y sellado.");
    } catch (err) {
      setConnectionError(
        err instanceof Error ? err.message : "No se pudo generar el Dossier AEPD.",
      );
    } finally {
      setDownloadingDossier(false);
    }
  };

  const handleRefreshLedgerFilters = useCallback(async (mod: string, q: string) => {
    try {
      const res = await fetchLedgerEvents({ module: mod || undefined, q: q || undefined, limit: 150 });
      setLedgerEvents(res.events);
      setLedgerTotal(res.total);
    } catch {
      // Keep previous view on transient error
    }
  }, []);

  useEffect(() => {
    if (activeView === "ledger" && health !== null) {
      void handleRefreshLedgerFilters(ledgerModuleFilter, ledgerQuery);
    }
  }, [activeView, health, ledgerModuleFilter, ledgerQuery, handleRefreshLedgerFilters]);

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

  const handleCreateWorkspace = async (name: string, template: WorkspaceTemplateId) => {
    await createWorkspace(name, template);
    await activateWorkspace(name);
    resetDrawers();
    await loadWorkspace();
    const tplLabel = template === "spain_sme_baseline" ? " (plantilla España 6+2)" : " (vacío)";
    showNotice(`Workspace "${name}" creado y activado${tplLabel}.`);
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
  const activeWorkspaceInfo = workspaces.find((ws) => ws.name === activeWorkspace) ?? null;

  const handleToggleSidebar = () => {
    setSidebarCollapsed((prev) => {
      const next = !prev;
      writeSidebarCollapsed(next);
      return next;
    });
  };

  const handleLockSession = useCallback(async () => {
    await lockLocalAuth();
    setPaletteOpen(false);
    setAuthStatus((prev) => (prev ? { ...prev, unlocked: false } : prev));
  }, []);

  const sidebarBadges: Partial<Record<AppViewId, number>> = useMemo(
    () => ({
      opinions: analytics?.opinions_risk_assumed_count ?? 0,
      privacy_gate: analytics?.privacy_gate_pending ?? 0,
      dsar: analytics?.dsar_overdue_count ?? 0,
      incidents: analytics?.incidents_urgent_clocks ?? 0,
      capa: analytics?.capa_overdue_count ?? 0,
      retention: analytics?.retention_overdue_count ?? 0,
    }),
    [analytics]
  );

  const paletteRecords: PaletteRecordItem[] = useMemo(
    () => [
      ...entries.map((e) => ({
        id: e.activity.id,
        label: e.activity.name,
        meta: "RAT Vivo",
        view: "rat" as AppViewId,
      })),
      ...vendors.map((v) => ({
        id: v.vendor.id,
        label: v.vendor.name,
        meta: "Proveedor Art. 28",
        view: "vendors" as AppViewId,
      })),
      ...incidents.map((i) => ({
        id: i.ticket.incident_id,
        label: i.ticket.title,
        meta: "SOC ↔ DPO",
        view: "incidents" as AppViewId,
      })),
      ...dsarRequests.map((d) => ({
        id: d.request.request_id,
        label: d.request.requester_ref,
        meta: "DSAR ARSOPOL",
        view: "dsar" as AppViewId,
      })),
      ...capaActions.map((c) => ({
        id: c.capa_id,
        label: c.title,
        meta: "CAPA",
        view: "capa" as AppViewId,
      })),
      ...opinions.map((o) => ({
        id: o.opinion_id,
        label: o.subject,
        meta: "Dictamen DPO",
        view: "opinions" as AppViewId,
      })),
    ],
    [entries, vendors, incidents, dsarRequests, capaActions, opinions]
  );

  const paletteActions: PaletteActionItem[] = useMemo(
    () => [
      {
        id: "new-rat",
        label: "Nuevo RAT",
        onRun: () => {
          handleSelectView("rat");
          setEditingActivity(null);
          setDraftActivity(null);
          setFormOpen(true);
        },
      },
      {
        id: "open-pg",
        label: "Abrir Privacy Gate (Art. 25)",
        onRun: () => handleSelectView("privacy_gate"),
      },
      {
        id: "open-opinions",
        label: "Abrir Dictámenes DPO (Art. 39)",
        onRun: () => handleSelectView("opinions"),
      },
      {
        id: "open-vault",
        label: "Abrir Bóveda de Evidencias SHA-256",
        onRun: () => handleSelectView("vault"),
      },
      {
        id: "open-annual-report",
        label: "Abrir Memoria Anual del DPO y Diff",
        onRun: () => handleSelectView("audit"),
      },
      {
        id: "open-consultancy",
        label: "Abrir Vista Multi-Empresa (Modo Consultoría)",
        onRun: () => handleSelectView("consultancy"),
      },
      {
        id: "open-starter-kit",
        label: "Abrir asistente Starter Kit",
        onRun: () => setStarterKitOpen(true),
      },
      {
        id: "export-ics",
        label: "Exportar calendario de vencimientos (.ics)",
        onRun: () => {
          void downloadRadarIcs(30);
          showNotice("Calendario .ics de vencimientos descargado.");
        },
      },
      {
        id: "download-dossier",
        label: "Descargar Dossier AEPD (.zip)",
        onRun: () => void handleDownloadDossier(),
      },
      {
        id: "toggle-theme",
        label: theme === "dark" ? "Cambiar a modo claro" : "Cambiar a modo oscuro",
        onRun: toggleTheme,
      },
      ...(authStatus?.auth_enabled
        ? [
            {
              id: "lock-session",
              label: "Bloquear sesión local",
              onRun: () => void handleLockSession(),
            },
          ]
        : []),
    ],
    [authStatus?.auth_enabled, handleDownloadDossier, handleLockSession, handleSelectView, theme, toggleTheme]
  );

  if (authStatus === null) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[var(--bg)] text-xs text-[var(--text-secondary)]">
        Iniciando DataLedger...
      </div>
    );
  }

  if (authStatus.auth_enabled && !authStatus.unlocked) {
    return (
      <AuthLockScreen
        configured={authStatus.configured}
        theme={theme}
        timeoutMinutes={authStatus.session_timeout_minutes}
        onToggleTheme={toggleTheme}
        onUnlocked={() =>
          setAuthStatus((prev) =>
            prev ? { ...prev, configured: true, unlocked: true } : prev
          )
        }
      />
    );
  }

  return (
    <AppShell
      sidebar={
        <SidebarNav
          activeView={activeView}
          collapsed={sidebarCollapsed}
          theme={theme}
          badges={sidebarBadges}
          onSelectView={handleSelectView}
          onToggleCollapse={handleToggleSidebar}
        />
      }
      topbar={
        <TopBar
          activeView={activeView}
          health={health}
          connected={connected}
          theme={theme}
          exportingFormat={exportingFormat}
          activeWorkspace={activeWorkspace}
          workspaces={workspaces}
          onSwitchWorkspace={handleSwitchWorkspace}
          onCreateWorkspace={handleCreateWorkspace}
          onDownloadWorkspaceBackup={handleDownloadWorkspaceBackup}
          onRestoreWorkspaceBackup={handleRestoreWorkspaceBackup}
          onShutdownServer={handleShutdownServer}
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
          onCreateCapa={() => {
            setEditingCapa(null);
            setCapaPrefill(null);
            setCapaModalOpen(true);
          }}
          onCreateTraining={() => {
            setEditingTraining(null);
            setTrainingModalOpen(true);
          }}
          onCreateOpinion={() => setOpinionModalOpen(true)}
          onOpenPrivacyGate={() => handleSelectView("privacy_gate")}
          onOpenConsultancy={() => handleSelectView("consultancy")}
          onOpenCommandPalette={() => setPaletteOpen(true)}
          onLockSession={authStatus.auth_enabled ? () => void handleLockSession() : undefined}
          onDownloadDossier={() => void handleDownloadDossier()}
          downloadingDossier={downloadingDossier}
          onExport={handleExport}
        />
      }
    >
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

        {viewSwitching ? (
          <ViewSkeleton />
        ) : activeView === "pulse" ? (
          <ExecutivePulseView
            analytics={analytics}
            loading={loading}
            onNavigate={handleSelectView}
            onNotify={showNotice}
          />
        ) : activeView === "privacy_gate" ? (
          <PrivacyGatePanel
            connected={connected}
            onDataChanged={() => void loadWorkspace()}
            onNavigate={setActiveView}
          />
        ) : activeView === "fine_estimator" ? (
          <FineEstimatorPanel
            connected={connected}
            incidentIds={incidents.map((i) => i.ticket.incident_id)}
            ratIds={entries.map((e) => e.activity.id)}
          />
        ) : activeView === "crosswalk" ? (
          <CrosswalkPanel
            connected={connected}
            onNavigate={setActiveView}
            onCreateCapaFromCrosswalk={(prefill) => {
              setEditingCapa(null);
              setCapaPrefill(prefill);
              setCapaModalOpen(true);
            }}
          />
        ) : activeView === "rat" ? (
          <>
            <KpiStrip kpis={kpis} loading={loading} />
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
              onOpenTemplates={() => setTemplateMode("rat")}
              onOpenCsvImport={() => setCsvImportMode("rat")}
              onOpenStarterKit={() => setStarterKitOpen(true)}
            />
          </>
        ) : activeView === "lineage" ? (
          <DataLineageMap
            graph={lineageGraph}
            loading={loading}
            darkMode={theme === "dark"}
            onInspectRat={(id) => setSelectedActivityId(id)}
            onInspectVendor={(id) => setSelectedVendorId(id)}
          />
        ) : activeView === "shadow" ? (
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
        ) : activeView === "retention" ? (
          <RetentionPanel
            items={retentionItems}
            loading={loading}
            onSaveSchedule={handleSaveRetentionSchedule}
            onEmitCertificate={handleEmitRetentionCertificate}
            onCreateCapa={handleOpenCapaPrefill}
          />
        ) : activeView === "incidents" ? (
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
        ) : activeView === "dsar" ? (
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
            onNotify={showNotice}
          />
        ) : activeView === "capa" ? (
          <CapaPanel
            actions={capaActions}
            suggestions={capaSuggestions}
            loading={loading}
            onCreateFromSuggestion={handleCreateCapa}
            onQuickStatus={handleQuickCapaStatus}
            onEdit={(action) => {
              setCapaPrefill(null);
              setEditingCapa(action);
              setCapaModalOpen(true);
            }}
          />
        ) : activeView === "ledger" ? (
          <AuditLedgerPanel
            events={ledgerEvents}
            total={ledgerTotal}
            verification={ledgerVerification}
            loading={loading}
            verifying={ledgerVerifying}
            moduleFilter={ledgerModuleFilter}
            query={ledgerQuery}
            onModuleFilterChange={setLedgerModuleFilter}
            onQueryChange={setLedgerQuery}
            onVerify={handleVerifyLedger}
          />
        ) : activeView === "training" ? (
          <TrainingPanel
            items={trainingItems}
            loading={loading}
            onEdit={(session) => {
              setEditingTraining(session);
              setTrainingModalOpen(true);
            }}
            onCreateCapa={handleOpenCapaPrefill}
            onNotify={showNotice}
          />
        ) : activeView === "opinions" ? (
          <DpoOpinionsPanel
            opinions={opinions}
            loading={loading}
            onRefresh={loadWorkspace}
            onNotify={showNotice}
            createOpen={opinionModalOpen}
            onCloseCreate={() => setOpinionModalOpen(false)}
            onOpenCreate={() => setOpinionModalOpen(true)}
          />
        ) : activeView === "vault" ? (
          <EvidenceVaultPanel
            activeWorkspace={activeWorkspace}
            onNotify={showNotice}
          />
        ) : activeView === "consultancy" ? (
          <MultiWorkspacePanel
            activeWorkspace={activeWorkspace}
            onSelectWorkspace={async (wsName) => {
              await handleSwitchWorkspace(wsName);
              handleSelectView("pulse");
            }}
          />
        ) : activeView === "audit" ? (
          <AuditEvidencesView
            activeWorkspace={activeWorkspace}
            workspaceInfo={activeWorkspaceInfo}
            onDownloadBackup={handleDownloadWorkspaceBackup}
            onRestoreBackup={handleRestoreWorkspaceBackup}
            onNavigate={handleSelectView}
            onNotify={showNotice}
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
            onOpenTemplates={() => setTemplateMode("vendor")}
            onOpenCsvImport={() => setCsvImportMode("vendor")}
            onNotify={showNotice}
          />
        )}

      <footer className="px-1 pt-4 text-[11px] text-[var(--text-secondary)]">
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
        onCreateCapa={handleOpenCapaPrefill}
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
        onCreateCapa={handleOpenCapaPrefill}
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
        onCreateCapa={handleOpenCapaPrefill}
      />

      <VendorFormModal
        open={vendorModalOpen}
        editingVendor={editingVendor}
        ratEntries={entries}
        onClose={() => setVendorModalOpen(false)}
        onSave={handleSaveVendor}
      />

      <CapaFormModal
        key={`${capaModalOpen}-${editingCapa?.capa_id ?? "new"}-${capaPrefill?.source_entity_id ?? ""}`}
        open={capaModalOpen}
        editing={editingCapa}
        prefill={capaPrefill}
        onClose={() => {
          setCapaModalOpen(false);
          setEditingCapa(null);
          setCapaPrefill(null);
        }}
        onCreate={handleCreateCapa}
        onUpdate={handleUpdateCapa}
      />

      <TrainingFormModal
        key={`${trainingModalOpen}-${editingTraining?.session_id ?? "new"}`}
        open={trainingModalOpen}
        editing={editingTraining}
        onClose={() => {
          setTrainingModalOpen(false);
          setEditingTraining(null);
        }}
        onCreate={handleCreateTraining}
        onUpdate={handleUpdateTraining}
      />

      <CommandPalette
        open={paletteOpen}
        records={paletteRecords}
        actions={paletteActions}
        onClose={() => setPaletteOpen(false)}
        onNavigate={handleSelectView}
      />

      <ToastContainer toasts={toasts} onDismiss={dismissToast} />

      <StarterKitModal
        open={starterKitOpen}
        onClose={() => setStarterKitOpen(false)}
        onApplied={(msg) => {
          showNotice(msg);
          void loadWorkspace();
        }}
      />

      <TemplateLibraryModal
        open={templateMode !== null}
        mode={templateMode ?? "rat"}
        onClose={() => setTemplateMode(null)}
        onCloned={(msg) => {
          showNotice(msg);
          void loadWorkspace();
        }}
      />

      <CsvImportModal
        open={csvImportMode !== null}
        mode={csvImportMode ?? "rat"}
        onClose={() => setCsvImportMode(null)}
        onImported={(msg) => {
          showNotice(msg);
          void loadWorkspace();
        }}
      />
    </AppShell>
  );
}
