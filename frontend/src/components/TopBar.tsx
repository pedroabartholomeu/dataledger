import { useEffect, useRef, useState } from "react";
import {
  CaretDown,
  DownloadSimple,
  Globe,
  LockSimple,
  MagnifyingGlass,
  Moon,
  Plus,
  Power,
  ShieldPlus,
  Sun,
} from "@phosphor-icons/react";

import type { ThemeMode } from "../hooks/useTheme";
import type { ExportFormat, HealthResponse } from "../types/rat";
import type { WorkspaceInfo, WorkspaceTemplateId } from "../types/workspaces";
import { getViewMeta, type AppViewId } from "../utils/navigation";
import { Tooltip } from "./Tooltip";
import { WorkspaceSwitcher } from "./WorkspaceSwitcher";

interface TopBarProps {
  activeView: AppViewId;
  health: HealthResponse | null;
  connected: boolean;
  theme: ThemeMode;
  exportingFormat: ExportFormat | null;
  activeWorkspace: string;
  workspaces: WorkspaceInfo[];
  onSwitchWorkspace: (name: string) => Promise<void>;
  onCreateWorkspace: (name: string, template: WorkspaceTemplateId) => Promise<void>;
  onDownloadWorkspaceBackup: (name: string) => Promise<void>;
  onRestoreWorkspaceBackup: (name: string, file: File) => Promise<void>;
  onShutdownServer: () => Promise<void>;
  onToggleTheme: () => void;
  onCreateNew: () => void;
  onCreateIncident: () => void;
  onCreateDsar: () => void;
  onCreateVendor: () => void;
  onCreateCapa: () => void;
  onCreateTraining: () => void;
  onCreateOpinion?: () => void;
  onOpenPrivacyGate: () => void;
  onOpenConsultancy?: () => void;
  onOpenCommandPalette?: () => void;
  onLockSession?: () => void;
  onDownloadDossier: () => void;
  downloadingDossier: boolean;
  onExport: (format: ExportFormat) => void;
}

const EXPORT_OPTIONS: { format: ExportFormat; label: string }[] = [
  { format: "pdf", label: "PDF (Ejecutivo)" },
  { format: "csv", label: "CSV" },
  { format: "markdown", label: "Markdown" },
  { format: "json", label: "JSON" },
];

export function TopBar({
  activeView,
  health,
  connected,
  theme,
  exportingFormat,
  activeWorkspace,
  workspaces,
  onSwitchWorkspace,
  onCreateWorkspace,
  onDownloadWorkspaceBackup,
  onRestoreWorkspaceBackup,
  onShutdownServer,
  onToggleTheme,
  onCreateNew,
  onCreateIncident,
  onCreateDsar,
  onCreateVendor,
  onCreateCapa,
  onCreateTraining,
  onCreateOpinion,
  onOpenPrivacyGate,
  onOpenConsultancy,
  onOpenCommandPalette,
  onLockSession,
  onDownloadDossier,
  downloadingDossier,
  onExport,
}: TopBarProps) {
  const [exportOpen, setExportOpen] = useState(false);
  const [confirmShutdown, setConfirmShutdown] = useState(false);
  const exportRef = useRef<HTMLDivElement | null>(null);
  const meta = getViewMeta(activeView);

  useEffect(() => {
    if (!exportOpen) {
      return;
    }
    const handleOutside = (event: MouseEvent) => {
      if (exportRef.current && !exportRef.current.contains(event.target as Node)) {
        setExportOpen(false);
      }
    };
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setExportOpen(false);
      }
    };
    document.addEventListener("mousedown", handleOutside);
    window.addEventListener("keydown", handleKey);
    return () => {
      document.removeEventListener("mousedown", handleOutside);
      window.removeEventListener("keydown", handleKey);
    };
  }, [exportOpen]);

  return (
    <header className="sticky top-0 z-30 flex h-[52px] shrink-0 items-center justify-between gap-3 overflow-visible border-b border-[var(--border)] bg-[var(--surface)]/95 px-4 backdrop-blur-sm">
      <div className="flex min-w-0 items-center gap-2 text-xs">
        <span className="hidden truncate text-[var(--text-secondary)] sm:inline">
          {meta.sectionLabel}
        </span>
        <span className="hidden text-[var(--border)] sm:inline">/</span>
        <h1 className="truncate font-heading text-sm font-bold whitespace-nowrap text-[var(--text-primary)]">
          {meta.label}
        </h1>
        {activeWorkspace === "demo" && (
          <span className="hidden rounded border border-amber-500/45 bg-amber-500/15 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide whitespace-nowrap text-amber-800 md:inline-flex dark:border-amber-400/45 dark:text-amber-300">
            ENTORNO DEMO
          </span>
        )}
      </div>

      <div className="flex shrink-0 items-center gap-1.5">
        {onOpenCommandPalette && (
          <Tooltip label="Buscar (Ctrl+K)" placement="bottom" align="center">
            <button
              type="button"
              onClick={onOpenCommandPalette}
              aria-label="Abrir paleta de comandos"
              className="inline-flex h-7 cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2 text-[11px] font-medium whitespace-nowrap text-[var(--text-secondary)] hover:bg-[var(--surface)] hover:text-[var(--text-primary)]"
            >
              <MagnifyingGlass size={13} aria-hidden="true" />
              <span className="hidden font-mono text-[10px] xl:inline">Ctrl+K</span>
            </button>
          </Tooltip>
        )}
        {activeView === "rat" && (
          <div className="relative" ref={exportRef}>
            <button
              type="button"
              disabled={!connected || exportingFormat !== null}
              aria-expanded={exportOpen}
              onClick={() => setExportOpen((prev) => !prev)}
              className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-xs font-medium whitespace-nowrap text-[var(--text-primary)] hover:bg-[var(--surface)] disabled:opacity-50"
            >
              <DownloadSimple size={14} aria-hidden="true" />
              {exportingFormat ? "..." : "Exportar"}
              <CaretDown size={11} aria-hidden="true" />
            </button>
            {exportOpen && (
              <div
                role="menu"
                className="absolute right-0 top-full z-50 mt-1 w-36 rounded border border-[var(--border)] bg-[var(--surface)] p-1 shadow-sm"
              >
                {EXPORT_OPTIONS.map(({ format, label }) => (
                  <button
                    key={format}
                    type="button"
                    disabled={exportingFormat !== null}
                    onClick={() => {
                      setExportOpen(false);
                      onExport(format);
                    }}
                    className="flex w-full cursor-pointer items-center rounded px-2.5 py-1.5 text-left text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--bg)] disabled:opacity-50"
                  >
                    {label}
                  </button>
                ))}
              </div>
            )}
          </div>
        )}

        {activeView === "rat" && (
          <button
            type="button"
            onClick={onCreateNew}
            disabled={!connected}
            className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-2.5 py-1 text-xs font-medium whitespace-nowrap text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
          >
            <Plus size={13} weight="bold" aria-hidden="true" />
            Nuevo RAT
          </button>
        )}
        {activeView === "incidents" && (
          <button
            type="button"
            onClick={onCreateIncident}
            disabled={!connected}
            className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-2.5 py-1 text-xs font-medium whitespace-nowrap text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
          >
            <Plus size={13} weight="bold" aria-hidden="true" />
            Nuevo ticket
          </button>
        )}
        {activeView === "dsar" && (
          <button
            type="button"
            onClick={onCreateDsar}
            disabled={!connected}
            className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-2.5 py-1 text-xs font-medium whitespace-nowrap text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
          >
            <Plus size={13} weight="bold" aria-hidden="true" />
            Nueva DSAR
          </button>
        )}
        {activeView === "vendors" && (
          <button
            type="button"
            onClick={onCreateVendor}
            disabled={!connected}
            className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-2.5 py-1 text-xs font-medium whitespace-nowrap text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
          >
            <Plus size={13} weight="bold" aria-hidden="true" />
            Nuevo tercero
          </button>
        )}
        {activeView === "capa" && (
          <button
            type="button"
            onClick={onCreateCapa}
            disabled={!connected}
            className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-2.5 py-1 text-xs font-medium whitespace-nowrap text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
          >
            <Plus size={13} weight="bold" aria-hidden="true" />
            Nueva CAPA
          </button>
        )}
        {activeView === "training" && (
          <button
            type="button"
            onClick={onCreateTraining}
            disabled={!connected}
            className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-2.5 py-1 text-xs font-medium whitespace-nowrap text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
          >
            <Plus size={13} weight="bold" aria-hidden="true" />
            Nueva sesión
          </button>
        )}
        {activeView === "opinions" && onCreateOpinion && (
          <button
            type="button"
            onClick={onCreateOpinion}
            disabled={!connected}
            className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-2.5 py-1 text-xs font-medium whitespace-nowrap text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
          >
            <Plus size={13} weight="bold" aria-hidden="true" />
            Nuevo dictamen
          </button>
        )}

        {activeView !== "privacy_gate" && (
          <button
            type="button"
            onClick={onOpenPrivacyGate}
            disabled={!connected}
            title="Abrir Privacy Gate (Art. 25 RGPD)"
            className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-xs font-medium whitespace-nowrap text-[var(--text-primary)] hover:bg-[var(--surface)] disabled:opacity-50"
          >
            <ShieldPlus size={13} aria-hidden="true" />
            Privacy Gate
          </button>
        )}

        <button
          type="button"
          onClick={onDownloadDossier}
          disabled={!connected || downloadingDossier}
          title="Descargar Dossier de Inspección AEPD (.zip)"
          className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-xs font-medium whitespace-nowrap text-[var(--text-primary)] hover:bg-[var(--surface)] disabled:opacity-50"
        >
          <DownloadSimple size={13} aria-hidden="true" />
          {downloadingDossier ? "..." : "Dossier .zip"}
        </button>

        <WorkspaceSwitcher
          connected={connected}
          activeWorkspace={activeWorkspace}
          workspaces={workspaces}
          telemetryEnabled={health?.telemetry_enabled ?? false}
          onSwitch={onSwitchWorkspace}
          onCreate={onCreateWorkspace}
          onDownloadBackup={onDownloadWorkspaceBackup}
          onRestoreBackup={onRestoreWorkspaceBackup}
          onShutdown={onShutdownServer}
        />

        {onOpenConsultancy && (
          <Tooltip label="Vista Multi-Empresa" placement="bottom" align="right">
            <button
              type="button"
              onClick={onOpenConsultancy}
              aria-label="Abrir Vista Multi-Empresa"
              className={`inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded border transition-colors ${
                activeView === "consultancy"
                  ? "border-[var(--text-primary)] bg-[var(--text-primary)] text-[var(--surface)]"
                  : "border-[var(--border)] bg-[var(--bg)] text-[var(--text-primary)] hover:bg-[var(--surface)] dark:border-white/25 dark:bg-[var(--surface)] dark:text-[#F7F6F2]"
              }`}
            >
              <Globe size={14} weight="bold" aria-hidden="true" />
            </button>
          </Tooltip>
        )}

        {onLockSession && (
          <Tooltip label="Bloquear sesión" placement="bottom" align="right">
            <button
              type="button"
              onClick={onLockSession}
              aria-label="Bloquear sesión"
              className="inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded border border-[var(--border)] bg-[var(--bg)] text-[var(--text-primary)] hover:bg-[var(--surface)] dark:border-white/25 dark:bg-[var(--surface)] dark:text-[#F7F6F2]"
            >
              <LockSimple size={14} weight="bold" aria-hidden="true" />
            </button>
          </Tooltip>
        )}

        <Tooltip
          label={theme === "dark" ? "Modo claro" : "Modo oscuro"}
          placement="bottom"
          align="right"
        >
          <button
            type="button"
            onClick={onToggleTheme}
            aria-label={theme === "dark" ? "Cambiar a modo claro" : "Cambiar a modo oscuro"}
            className="inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded border border-[var(--border)] bg-[var(--bg)] text-[var(--text-primary)] hover:bg-[var(--surface)] dark:border-white/25 dark:bg-[var(--surface)] dark:text-[#F7F6F2]"
          >
            {theme === "dark" ? (
              <Sun size={15} weight="bold" aria-hidden="true" />
            ) : (
              <Moon size={15} weight="bold" aria-hidden="true" />
            )}
          </button>
        </Tooltip>

        {confirmShutdown ? (
          <div className="inline-flex items-center gap-1">
            <button
              type="button"
              onClick={() => {
                setConfirmShutdown(false);
                void onShutdownServer();
              }}
              className="cursor-pointer rounded border border-[var(--critical)] bg-[var(--critical)] px-2 py-0.5 text-[11px] font-medium text-white"
            >
              Apagar
            </button>
            <button
              type="button"
              onClick={() => setConfirmShutdown(false)}
              className="cursor-pointer rounded border border-[var(--border)] px-1.5 py-0.5 text-[11px] text-[var(--text-secondary)]"
            >
              No
            </button>
          </div>
        ) : (
          <Tooltip label="Apagar servidor local" placement="bottom" align="right">
            <button
              type="button"
              disabled={!connected}
              onClick={() => setConfirmShutdown(true)}
              aria-label="Apagar servidor local"
              className="inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded border border-[var(--border)] bg-[var(--bg)] text-[var(--critical)] hover:bg-[var(--critical)]/10 disabled:opacity-50 dark:border-red-400/40 dark:bg-[var(--surface)] dark:text-[#F87171]"
            >
              <Power size={15} weight="bold" aria-hidden="true" />
            </button>
          </Tooltip>
        )}
      </div>
    </header>
  );
}
