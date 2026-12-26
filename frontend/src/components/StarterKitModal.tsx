import { useState } from "react";
import { Rocket, X } from "@phosphor-icons/react";

import { applyStarterKit } from "../api/productivityClient";
import type { StarterKitInput, StarterKitProfile } from "../types/productivity";

interface StarterKitModalProps {
  open: boolean;
  onClose: () => void;
  onApplied: (summary: string) => void;
}

const PROFILES: { id: StarterKitProfile; label: string; desc: string }[] = [
  { id: "pyme", label: "Pyme estándar", desc: "Operativa habitual en España" },
  { id: "ecommerce", label: "E-commerce", desc: "Pedidos, pagos y envíos online" },
  { id: "clinic", label: "Clínica / Salud", desc: "Categorías especiales Art. 9" },
  { id: "saas", label: "SaaS / Tech", desc: "Plataforma cloud y usuarios" },
];

const QUESTIONS: [keyof Omit<StarterKitInput, "profile">, string][] = [
  ["has_employees", "¿Tienes empleados en plantilla?"],
  ["has_web_newsletter", "¿Tienes web comercial o newsletter?"],
  ["has_cctv", "¿Tienes cámaras de videovigilancia?"],
  ["has_health_art9", "¿Tratas datos de salud (Art. 9)?"],
  ["has_non_eea_saas", "¿Usas herramientas SaaS fuera del EEE?"],
  ["uses_ai", "¿Utilizas sistemas de IA o automatización?"],
];

export function StarterKitModal({ open, onClose, onApplied }: StarterKitModalProps) {
  const [form, setForm] = useState<StarterKitInput>({
    profile: "pyme",
    has_employees: true,
    has_web_newsletter: true,
    has_cctv: false,
    has_health_art9: false,
    has_non_eea_saas: false,
    uses_ai: false,
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  const handleApply = async () => {
    setBusy(true);
    setError(null);
    try {
      const res = await applyStarterKit(form);
      onApplied(
        `Starter Kit (${res.profile}): ${res.created_rat_ids.length} RAT, ${res.created_vendor_ids.length} proveedor(es) y ${res.created_capa_ids.length} CAPA creados.`
      );
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo aplicar el Starter Kit.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-[70] flex items-center justify-center bg-black/45 p-4" onClick={onClose}>
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Asistente Starter Kit"
        className="w-full max-w-xl rounded-lg border border-[var(--border)] bg-[var(--surface)] p-5 shadow-xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-[var(--border)] pb-3">
          <div className="flex items-center gap-2">
            <Rocket size={16} className="text-[var(--text-primary)]" />
            <h3 className="font-heading text-sm font-bold text-[var(--text-primary)]">
              Asistente Starter Kit (1 clic)
            </h3>
          </div>
          <button type="button" onClick={onClose} aria-label="Cerrar" className="cursor-pointer">
            <X size={16} />
          </button>
        </div>

        <p className="mt-3 text-xs text-[var(--text-secondary)]">
          Genera automáticamente borradores de RAT Vivo, calendarios Art. 32 LOPDGDD y tareas CAPA iniciales (sellado en SHA-256).
        </p>

        <div className="mt-3 grid grid-cols-2 gap-2">
          {PROFILES.map((p) => {
            const active = form.profile === p.id;
            return (
              <button
                key={p.id}
                type="button"
                onClick={() => setForm((prev) => ({ ...prev, profile: p.id }))}
                className={`cursor-pointer rounded border p-2.5 text-left text-xs ${
                  active
                    ? "border-[var(--text-primary)] bg-[var(--text-primary)] text-[var(--surface)]"
                    : "border-[var(--border)] bg-[var(--bg)] text-[var(--text-primary)]"
                }`}
              >
                <p className="font-semibold">{p.label}</p>
                <p className={`text-[10px] ${active ? "text-[var(--surface)]/80" : "text-[var(--text-secondary)]"}`}>
                  {p.desc}
                </p>
              </button>
            );
          })}
        </div>

        <div className="mt-4 space-y-2 rounded border border-[var(--border)] bg-[var(--bg)] p-3 text-xs">
          {QUESTIONS.map(([key, label]) => (
            <label key={key} className="flex cursor-pointer items-center justify-between gap-2">
              <span className="text-[var(--text-primary)]">{label}</span>
              <input
                type="checkbox"
                checked={form[key]}
                onChange={(e) => setForm((prev) => ({ ...prev, [key]: e.target.checked }))}
              />
            </label>
          ))}
        </div>

        {error && <p className="mt-2 text-xs text-[var(--critical)]">{error}</p>}

        <div className="mt-4 flex justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className="cursor-pointer rounded border border-[var(--border)] px-3 py-1.5 text-xs"
          >
            Cancelar
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => void handleApply()}
            className="cursor-pointer rounded bg-[var(--text-primary)] px-3 py-1.5 text-xs font-semibold text-[var(--surface)] disabled:opacity-50"
          >
            {busy ? "Generando..." : "Generar borradores en 1 clic"}
          </button>
        </div>
      </div>
    </div>
  );
}
