import { useState } from "react";
import { Check, Copy, Key, LockKey, Moon, Sun } from "@phosphor-icons/react";

import { setupLocalAuth, unlockLocalAuth } from "../api/authClient";
import type { ThemeMode } from "../hooks/useTheme";

interface AuthLockScreenProps {
  configured: boolean;
  theme: ThemeMode;
  timeoutMinutes: number;
  onToggleTheme: () => void;
  onUnlocked: () => void;
}

export function AuthLockScreen({
  configured,
  theme,
  timeoutMinutes,
  onToggleTheme,
  onUnlocked,
}: AuthLockScreenProps) {
  const [mode, setMode] = useState<"password" | "generated_key">("password");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [secretInput, setSecretInput] = useState("");
  const [generatedKey, setGeneratedKey] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSetup = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (mode === "password") {
      if (password.length < 8) {
        setError("La contraseña maestra debe tener al menos 8 caracteres.");
        return;
      }
      if (password !== confirmPassword) {
        setError("Las contraseñas no coinciden.");
        return;
      }
    }
    setSubmitting(true);
    try {
      const res = await setupLocalAuth({
        mode,
        password: mode === "password" ? password : undefined,
        session_timeout_minutes: timeoutMinutes,
      });
      if (res.generated_key) {
        setGeneratedKey(res.generated_key);
      } else {
        onUnlocked();
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo configurar la protección local.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleUnlock = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await unlockLocalAuth(secretInput);
      setSecretInput("");
      onUnlocked();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Contraseña o llave local incorrecta.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleCopyKey = async () => {
    if (!generatedKey) return;
    try {
      await navigator.clipboard.writeText(generatedKey);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // portapapeles no disponible
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-[var(--bg)] p-4">
      <button
        type="button"
        onClick={onToggleTheme}
        aria-label={theme === "dark" ? "Cambiar a modo claro" : "Cambiar a modo oscuro"}
        className="fixed right-4 top-4 inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded border border-[var(--border)] bg-[var(--surface)] text-[var(--text-primary)]"
      >
        {theme === "dark" ? <Sun size={16} weight="bold" /> : <Moon size={16} weight="bold" />}
      </button>

      <div className="w-full max-w-md rounded-lg border border-[var(--border)] bg-[var(--surface)] p-6 shadow-sm">
        <div className="flex flex-col items-center text-center">
          <img
            src={theme === "dark" ? "/dataledger-icon-dark.png" : "/dataledger-icon-light.png"}
            alt="DataLedger"
            className="h-12 w-12 object-contain"
          />
          <h1 className="mt-3 font-heading text-xl font-bold tracking-tight text-[var(--text-primary)]">
            DataLedger
          </h1>
          <p className="mt-1 text-xs text-[var(--text-secondary)]">
            {configured
              ? "Sesión local protegida. Introduce tu contraseña o llave maestra para acceder."
              : "Configura la protección local antes de comenzar (solo se guarda un hash PBKDF2-SHA256)."}
          </p>
        </div>

        {generatedKey ? (
          <div className="mt-5 space-y-4">
            <div className="rounded border border-amber-500/50 bg-amber-500/10 p-3 text-xs text-amber-900 dark:text-amber-200">
              Guarda esta llave local en un lugar seguro. No volverá a mostrarse.
            </div>
            <div className="flex items-center justify-between gap-2 rounded border border-[var(--border)] bg-[var(--bg)] px-3 py-2.5">
              <span className="font-mono text-sm font-semibold tracking-wider text-[var(--text-primary)]">
                {generatedKey}
              </span>
              <button
                type="button"
                onClick={() => void handleCopyKey()}
                className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--surface)] px-2 py-1 text-xs text-[var(--text-primary)]"
              >
                {copied ? <Check size={14} className="text-[var(--ok)]" /> : <Copy size={14} />}
                {copied ? "Copiada" : "Copiar"}
              </button>
            </div>
            <button
              type="button"
              onClick={onUnlocked}
              className="w-full cursor-pointer rounded bg-[var(--text-primary)] px-4 py-2 text-xs font-semibold text-[var(--surface)] hover:opacity-90"
            >
              He guardado mi llave — Entrar a DataLedger
            </button>
          </div>
        ) : !configured ? (
          <form onSubmit={handleSetup} className="mt-5 space-y-4">
            <div className="grid grid-cols-2 gap-1 rounded border border-[var(--border)] bg-[var(--bg)] p-1 text-xs">
              <button
                type="button"
                onClick={() => setMode("password")}
                className={`inline-flex cursor-pointer items-center justify-center gap-1.5 rounded px-2 py-1.5 font-medium ${
                  mode === "password"
                    ? "bg-[var(--surface)] text-[var(--text-primary)] shadow-xs"
                    : "text-[var(--text-secondary)]"
                }`}
              >
                <LockKey size={14} />
                Contraseña
              </button>
              <button
                type="button"
                onClick={() => setMode("generated_key")}
                className={`inline-flex cursor-pointer items-center justify-center gap-1.5 rounded px-2 py-1.5 font-medium ${
                  mode === "generated_key"
                    ? "bg-[var(--surface)] text-[var(--text-primary)] shadow-xs"
                    : "text-[var(--text-secondary)]"
                }`}
              >
                <Key size={14} />
                Llave local
              </button>
            </div>

            {mode === "password" ? (
              <div className="space-y-3">
                <label className="block text-xs">
                  <span className="text-[var(--text-secondary)]">Contraseña maestra (mín. 8 caracteres)</span>
                  <input
                    type="password"
                    autoFocus
                    required
                    minLength={8}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-xs text-[var(--text-primary)]"
                  />
                </label>
                <label className="block text-xs">
                  <span className="text-[var(--text-secondary)]">Confirmar contraseña</span>
                  <input
                    type="password"
                    required
                    minLength={8}
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-xs text-[var(--text-primary)]"
                  />
                </label>
              </div>
            ) : (
              <p className="rounded border border-[var(--border)] bg-[var(--bg)] p-3 text-xs text-[var(--text-secondary)]">
                Se generará una llave aleatoria única (<span className="font-mono">DL-XXXX-XXXX-XXXX-XXXX</span>) y solo se almacenará su hash criptográfico en local.
              </p>
            )}

            {error && <p className="text-xs font-medium text-[var(--critical)]">{error}</p>}

            <button
              type="submit"
              disabled={submitting}
              className="w-full cursor-pointer rounded bg-[var(--text-primary)] px-4 py-2 text-xs font-semibold text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
            >
              {submitting
                ? "Configurando..."
                : mode === "generated_key"
                  ? "Generar llave local y acceder"
                  : "Guardar contraseña y acceder"}
            </button>
          </form>
        ) : (
          <form onSubmit={handleUnlock} className="mt-5 space-y-4">
            <label className="block text-xs">
              <span className="text-[var(--text-secondary)]">Contraseña maestra o llave local</span>
              <input
                type="password"
                autoFocus
                required
                value={secretInput}
                onChange={(e) => setSecretInput(e.target.value)}
                placeholder="Introduce tu clave..."
                className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-xs text-[var(--text-primary)]"
              />
            </label>

            {error && <p className="text-xs font-medium text-[var(--critical)]">{error}</p>}

            <button
              type="submit"
              disabled={submitting}
              className="w-full cursor-pointer rounded bg-[var(--text-primary)] px-4 py-2 text-xs font-semibold text-[var(--surface)] hover:opacity-90 disabled:opacity-50"
            >
              {submitting ? "Verificando..." : "Desbloquear sesión"}
            </button>
            <p className="text-center text-[11px] text-[var(--text-secondary)]">
              Bloqueo automático tras {timeoutMinutes} min de inactividad.
            </p>
          </form>
        )}
      </div>
    </div>
  );
}
