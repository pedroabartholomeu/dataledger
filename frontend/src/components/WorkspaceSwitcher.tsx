import { useEffect, useRef, useState, type ChangeEvent, type FormEvent } from "react";
import {
  CaretDown,
  Check,
  Database,
  DownloadSimple,
  Plus,
  Power,
  UploadSimple,
} from "@phosphor-icons/react";

import type { WorkspaceInfo, WorkspaceTemplateId } from "../types/workspaces";
import { StatusBadge } from "./StatusBadge";

interface WorkspaceSwitcherProps {
  connected: boolean;
  activeWorkspace: string;
  workspaces: WorkspaceInfo[];
  telemetryEnabled?: boolean;
  onSwitch: (name: string) => Promise<void>;
  onCreate: (name: string, template: WorkspaceTemplateId) => Promise<void>;
  onDownloadBackup: (name: string) => Promise<void>;
  onRestoreBackup: (name: string, file: File) => Promise<void>;
  onShutdown: () => Promise<void>;
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} B`;
  }
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(0)} KB`;
  }
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function WorkspaceSwitcher({
  connected,
  activeWorkspace,
  workspaces,
  telemetryEnabled = false,
  onSwitch,
  onCreate,
  onDownloadBackup,
  onRestoreBackup,
  onShutdown,
}: WorkspaceSwitcherProps) {
  const [open, setOpen] = useState(false);
  const [newName, setNewName] = useState("");
  const [template, setTemplate] = useState<WorkspaceTemplateId>("empty");
  const [busy, setBusy] = useState(false);
  const [confirmShutdown, setConfirmShutdown] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (!open) {
      return;
    }
    const handleOutside = (event: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    const handleEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", handleOutside);
    window.addEventListener("keydown", handleEscape);
    return () => {
      document.removeEventListener("mousedown", handleOutside);
      window.removeEventListener("keydown", handleEscape);
    };
  }, [open]);

  const handleSwitch = async (name: string) => {
    if (name === activeWorkspace || busy) {
      setOpen(false);
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await onSwitch(name);
      setOpen(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo cambiar de workspace.");
    } finally {
      setBusy(false);
    }
  };

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    const trimmed = newName.trim().toLowerCase();
    if (!trimmed) {
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await onCreate(trimmed, template);
      setNewName("");
      setTemplate("empty");
      setOpen(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo crear el workspace.");
    } finally {
      setBusy(false);
    }
  };

  const handleBackup = async () => {
    setBusy(true);
    setError(null);
    try {
      await onDownloadBackup(activeWorkspace);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo descargar el backup.");
    } finally {
      setBusy(false);
    }
  };

  const handleFileChange = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) {
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await onRestoreBackup(activeWorkspace, file);
      setOpen(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo restaurar el backup.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="relative" ref={containerRef}>
      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        disabled={!connected}
        aria-expanded={open}
        aria-label="Seleccionar workspace"
        title={connected ? `Workspace activo: ${activeWorkspace}` : "API local desconectada"}
        className={`inline-flex cursor-pointer items-center gap-1.5 rounded border px-2 py-0.5 text-xs font-medium whitespace-nowrap transition-colors disabled:cursor-not-allowed disabled:opacity-70 ${
          connected
            ? "border-[var(--ok)]/30 bg-[var(--ok)]/10 text-[var(--text-primary)] hover:bg-[var(--ok)]/15"
            : "border-[var(--critical)]/30 bg-[var(--critical)]/10 text-[var(--critical)]"
        }`}
      >
        <span
          className={`h-1.5 w-1.5 shrink-0 rounded-full ${
            connected ? "bg-[var(--ok)]" : "bg-[var(--critical)]"
          }`}
          aria-hidden="true"
        />
        <Database size={12} className="shrink-0 text-[var(--text-secondary)]" aria-hidden="true" />
        <span className="max-w-[120px] truncate">
          {connected ? activeWorkspace : "Desconectado"}
        </span>
        {connected && <CaretDown size={11} className="shrink-0" aria-hidden="true" />}
      </button>

      {open && (
        <div
          role="menu"
          className="absolute right-0 top-full z-50 mt-1.5 w-80 rounded border border-[var(--border)] bg-[var(--surface)] p-3 shadow-sm"
        >
          <div className="mb-2 flex items-center justify-between border-b border-[var(--border)] pb-2">
            <span className="text-[11px] font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
              Workspaces aislados (SQLite)
            </span>
            <StatusBadge tone="neutral">{workspaces.length}</StatusBadge>
          </div>

          <ul className="max-h-40 space-y-1 overflow-y-auto">
            {workspaces.map((ws) => (
              <li key={ws.name}>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void handleSwitch(ws.name)}
                  className={`flex w-full cursor-pointer items-center justify-between rounded px-2 py-1.5 text-left text-xs transition-colors ${
                    ws.name === activeWorkspace
                      ? "bg-[var(--bg)] font-medium text-[var(--text-primary)]"
                      : "text-[var(--text-secondary)] hover:bg-[var(--bg)]/60 hover:text-[var(--text-primary)]"
                  }`}
                >
                  <span className="flex min-w-0 items-center gap-1.5">
                    {ws.name === activeWorkspace ? (
                      <Check size={12} className="shrink-0 text-[var(--ok)]" aria-hidden="true" />
                    ) : (
                      <span className="inline-block w-3 shrink-0" aria-hidden="true" />
                    )}
                    <span className="truncate font-mono">{ws.name}</span>
                    {ws.is_demo && (
                      <span className="rounded border border-[var(--border)] px-1 text-[10px] text-[var(--text-secondary)]">
                        demo
                      </span>
                    )}
                  </span>
                  <span className="ml-2 shrink-0 text-[10px] tabular-nums text-[var(--text-secondary)]">
                    {formatBytes(ws.size_bytes)}
                  </span>
                </button>
              </li>
            ))}
          </ul>

          <form
            onSubmit={(e) => void handleCreate(e)}
            className="mt-2.5 space-y-2 border-t border-[var(--border)] pt-2.5"
          >
            <div className="flex items-center gap-1.5">
              <input
                type="text"
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                placeholder="nuevo-cliente"
                aria-label="Nombre de nuevo workspace"
                className="min-w-0 flex-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 font-mono text-xs text-[var(--text-primary)]"
              />
              <button
                type="submit"
                disabled={busy || newName.trim().length < 2}
                className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-2 py-1 text-xs font-medium text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
              >
                <Plus size={12} weight="bold" aria-hidden="true" />
                Crear
              </button>
            </div>
            <div className="grid grid-cols-2 gap-1" role="group" aria-label="Plantilla de workspace">
              <button
                type="button"
                onClick={() => setTemplate("empty")}
                className={`cursor-pointer rounded border px-2 py-1 text-left text-[10px] font-medium transition-colors ${
                  template === "empty"
                    ? "border-[var(--text-primary)] bg-[var(--text-primary)] text-[var(--surface)]"
                    : "border-[var(--border)] bg-[var(--bg)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                }`}
              >
                Workspace vacío
              </button>
              <button
                type="button"
                onClick={() => setTemplate("spain_sme_baseline")}
                className={`cursor-pointer rounded border px-2 py-1 text-left text-[10px] font-medium transition-colors ${
                  template === "spain_sme_baseline"
                    ? "border-[var(--text-primary)] bg-[var(--text-primary)] text-[var(--surface)]"
                    : "border-[var(--border)] bg-[var(--bg)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                }`}
              >
                Plantilla España (6+2)
              </button>
            </div>
          </form>

          <div className="mt-2.5 grid grid-cols-2 gap-1.5 border-t border-[var(--border)] pt-2.5">
            <button
              type="button"
              disabled={busy}
              onClick={() => void handleBackup()}
              className="inline-flex cursor-pointer items-center justify-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-[11px] font-medium text-[var(--text-primary)] hover:bg-[var(--surface)] disabled:opacity-50"
            >
              <DownloadSimple size={13} aria-hidden="true" />
              Backup .db
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => fileInputRef.current?.click()}
              className="inline-flex cursor-pointer items-center justify-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-[11px] font-medium text-[var(--text-primary)] hover:bg-[var(--surface)] disabled:opacity-50"
            >
              <UploadSimple size={13} aria-hidden="true" />
              Restaurar
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept=".db,.sqlite,.sqlite3"
              className="hidden"
              onChange={(e) => void handleFileChange(e)}
            />
          </div>

          {error && <p className="mt-2 text-[11px] text-[var(--critical)]">{error}</p>}

          <div className="mt-2.5 flex items-center justify-between border-t border-[var(--border)] pt-2">
            <span className="text-[10px] text-[var(--text-secondary)]">
              Telemetría: {telemetryEnabled ? "On" : "Off"}
            </span>
            {confirmShutdown ? (
              <div className="inline-flex items-center gap-1">
                <button
                  type="button"
                  disabled={busy}
                  onClick={async () => {
                    setBusy(true);
                    try {
                      await onShutdown();
                      setOpen(false);
                      setConfirmShutdown(false);
                    } catch (err) {
                      setError(err instanceof Error ? err.message : "No se pudo apagar el servidor.");
                    } finally {
                      setBusy(false);
                    }
                  }}
                  className="cursor-pointer rounded border border-[var(--critical)] bg-[var(--critical)] px-2 py-0.5 text-[10px] font-medium text-white disabled:opacity-50"
                >
                  Confirmar
                </button>
                <button
                  type="button"
                  onClick={() => setConfirmShutdown(false)}
                  className="cursor-pointer rounded border border-[var(--border)] px-1.5 py-0.5 text-[10px] text-[var(--text-secondary)]"
                >
                  No
                </button>
              </div>
            ) : (
              <button
                type="button"
                disabled={busy}
                onClick={() => setConfirmShutdown(true)}
                className="inline-flex cursor-pointer items-center gap-1 rounded px-1.5 py-0.5 text-[10px] font-medium text-[var(--critical)] hover:bg-[var(--critical)]/10 disabled:opacity-50"
              >
                <Power size={11} aria-hidden="true" />
                Apagar servidor
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
