import { useEffect, useRef, useState } from "react";
import {
  Buildings,
  CaretDown,
  ChartBar,
  DownloadSimple,
  FileMagnifyingGlass,
  Moon,
  Plus,
  ShieldCheck,
  Siren,
  Sun,
} from "@phosphor-icons/react";

import type { ThemeMode } from "../hooks/useTheme";
import type { ExportFormat, HealthResponse } from "../types/rat";
import type { WorkspaceInfo } from "../types/workspaces";
import { StatusBadge } from "./StatusBadge";
import { WorkspaceSwitcher } from "./WorkspaceSwitcher";

export type WorkspaceTab = "rat" | "shadow" | "incidents" | "dsar" | "vendors";

interface HeaderBarProps {
  health: HealthResponse | null;
  connected: boolean;
  theme: ThemeMode;
  activeTab: WorkspaceTab;
  exportingFormat: ExportFormat | null;
  activeWorkspace: string;
  workspaces: WorkspaceInfo[];
  onSwitchWorkspace: (name: string) => Promise<void>;
  onCreateWorkspace: (name: string) => Promise<void>;
  onDownloadWorkspaceBackup: (name: string) => Promise<void>;
  onRestoreWorkspaceBackup: (name: string, file: File) => Promise<void>;
  onShutdownServer: () => Promise<void>;
  onTabChange: (tab: WorkspaceTab) => void;
  onToggleTheme: () => void;
  onCreateNew: () => void;
  onCreateIncident: () => void;
  onCreateDsar: () => void;
  onCreateVendor: () => void;
  onExport: (format: ExportFormat) => void;
}

const EXPORT_OPTIONS: { format: ExportFormat; label: string }[] = [
  { format: "pdf", label: "PDF (Ejecutivo)" },
  { format: "csv", label: "CSV" },
  { format: "markdown", label: "Markdown" },
  { format: "json", label: "JSON" },
];

export function HeaderBar({
  health,
  connected,
  theme,
  activeTab,
  exportingFormat,
  activeWorkspace,
  workspaces,
  onSwitchWorkspace,
  onCreateWorkspace,
  onDownloadWorkspaceBackup,
  onRestoreWorkspaceBackup,
  onShutdownServer,
  onTabChange,
  onToggleTheme,
  onCreateNew,
  onCreateIncident,
  onCreateDsar,
  onCreateVendor,
  onExport,
}: HeaderBarProps) {
  const [exportOpen, setExportOpen] = useState(false);
  const exportRef = useRef<HTMLDivElement | null>(null);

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
    <header className="sticky top-0 z-20 border-b border-[var(--border)] bg-[var(--surface)]/95 backdrop-blur-sm">
      <div className="mx-auto flex max-w-7xl flex-col gap-2.5 px-3 py-3 sm:px-4 xl:flex-row xl:items-center xl:justify-between">
        <div className="flex shrink-0 items-center gap-2">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded border border-[var(--border)] bg-[var(--bg)] text-[var(--text-primary)]">
            <ShieldCheck size={18} weight="duotone" aria-hidden="true" />
          </div>
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-1.5 xl:flex-nowrap">
              <h1 className="font-heading text-base font-bold tracking-tight whitespace-nowrap text-[var(--text-primary)]">
                DPO Ops Hub
              </h1>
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
              {connected && health && !health.telemetry_enabled && (
                <StatusBadge tone="neutral" className="hidden 2xl:inline-flex">
                  Telemetría: Off
                </StatusBadge>
              )}
            </div>
            <p className="hidden text-[11px] whitespace-nowrap text-[var(--text-secondary)] 2xl:block">
              RAT · Shadow · SOC ↔ DPO · DSAR · Art. 28
            </p>
          </div>
        </div>

        <div className="flex shrink-0 flex-wrap items-center gap-1.5 xl:flex-nowrap">
          <nav
            className="inline-flex items-center rounded border border-[var(--border)] bg-[var(--bg)] p-0.5"
            aria-label="Módulos DPO Ops Hub"
          >
            <button
              type="button"
              onClick={() => onTabChange("rat")}
              className={`inline-flex cursor-pointer items-center gap-1.5 rounded px-2 py-1 text-xs font-medium whitespace-nowrap transition-colors ${
                activeTab === "rat"
                  ? "bg-[var(--surface)] text-[var(--text-primary)]"
                  : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              }`}
            >
              <ShieldCheck size={14} aria-hidden="true" />
              RAT Vivo
            </button>
            <button
              type="button"
              onClick={() => onTabChange("shadow")}
              className={`inline-flex cursor-pointer items-center gap-1.5 rounded px-2 py-1 text-xs font-medium whitespace-nowrap transition-colors ${
                activeTab === "shadow"
                  ? "bg-[var(--surface)] text-[var(--text-primary)]"
                  : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              }`}
            >
              <FileMagnifyingGlass size={14} aria-hidden="true" />
              Shadow Data
            </button>
            <button
              type="button"
              onClick={() => onTabChange("incidents")}
              className={`inline-flex cursor-pointer items-center gap-1.5 rounded px-2 py-1 text-xs font-medium whitespace-nowrap transition-colors ${
                activeTab === "incidents"
                  ? "bg-[var(--surface)] text-[var(--text-primary)]"
                  : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              }`}
            >
              <Siren size={14} aria-hidden="true" />
              SOC ↔ DPO
            </button>
            <button
              type="button"
              onClick={() => onTabChange("dsar")}
              className={`inline-flex cursor-pointer items-center gap-1 rounded px-2 py-1 text-xs font-medium whitespace-nowrap transition-colors ${
                activeTab === "dsar"
                  ? "bg-[var(--surface)] text-[var(--text-primary)]"
                  : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              }`}
            >
              <ChartBar size={14} aria-hidden="true" />
              DSAR &amp; KPIs
            </button>
            <button
              type="button"
              onClick={() => onTabChange("vendors")}
              className={`inline-flex cursor-pointer items-center gap-1 rounded px-2 py-1 text-xs font-medium whitespace-nowrap transition-colors ${
                activeTab === "vendors"
                  ? "bg-[var(--surface)] text-[var(--text-primary)]"
                  : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              }`}
            >
              <Buildings size={14} aria-hidden="true" />
              Proveedores
            </button>
          </nav>

          {activeTab === "rat" && (
            <div className="relative" ref={exportRef}>
              <button
                type="button"
                disabled={!connected || exportingFormat !== null}
                aria-expanded={exportOpen}
                aria-label="Exportar RAT oficial"
                onClick={() => setExportOpen((prev) => !prev)}
                className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs font-medium whitespace-nowrap text-[var(--text-primary)] transition-colors hover:bg-[var(--surface)] disabled:cursor-not-allowed disabled:opacity-50"
              >
                <DownloadSimple size={14} aria-hidden="true" />
                <span>{exportingFormat ? "..." : "Exportar"}</span>
                <CaretDown size={11} aria-hidden="true" />
              </button>
              {exportOpen && (
                <div
                  role="menu"
                  className="absolute right-0 top-full z-50 mt-1.5 w-40 rounded border border-[var(--border)] bg-[var(--surface)] p-1 shadow-sm"
                >
                  {EXPORT_OPTIONS.map(({ format, label }) => (
                    <button
                      key={format}
                      type="button"
                      role="menuitem"
                      disabled={exportingFormat !== null}
                      onClick={() => {
                        setExportOpen(false);
                        onExport(format);
                      }}
                      className="flex w-full cursor-pointer items-center justify-between rounded px-2.5 py-1.5 text-left text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--bg)] disabled:opacity-50"
                    >
                      <span>{label}</span>
                      {format === "pdf" && (
                        <span className="font-mono text-[10px] text-[var(--text-secondary)]">
                          A4
                        </span>
                      )}
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}

          <button
            type="button"
            onClick={
              activeTab === "incidents"
                ? onCreateIncident
                : activeTab === "dsar"
                  ? onCreateDsar
                  : activeTab === "vendors"
                    ? onCreateVendor
                    : onCreateNew
            }
            disabled={!connected}
            className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-2.5 py-1.5 text-xs font-medium whitespace-nowrap text-[var(--surface)] transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Plus size={14} weight="bold" aria-hidden="true" />
            {activeTab === "incidents"
              ? "Nuevo ticket"
              : activeTab === "dsar"
                ? "Nueva DSAR"
                : activeTab === "vendors"
                  ? "Nuevo tercero"
                  : "Nuevo RAT"}
          </button>

          <button
            type="button"
            onClick={onToggleTheme}
            aria-label={theme === "dark" ? "Cambiar a modo claro" : "Cambiar a modo oscuro"}
            title={theme === "dark" ? "Modo claro" : "Modo oscuro"}
            className="inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded border border-[var(--border)] bg-[var(--surface)] text-[var(--text-primary)] transition-colors hover:bg-[var(--bg)]"
          >
            {theme === "dark" ? <Sun size={16} aria-hidden="true" /> : <Moon size={16} aria-hidden="true" />}
          </button>
        </div>
      </div>
    </header>
  );
}
