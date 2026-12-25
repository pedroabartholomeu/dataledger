import { useCallback, useEffect, useState, type FormEvent } from "react";

import { getVendorSecurityPosture, saveVendorSecurityPosture } from "../api/riskClient";
import type {
  ENSCertLevel,
  VendorSecurityPostureInput,
  VendorSecuritySignal,
} from "../types/risk";
import type { CapaFormPrefill } from "./CapaFormModal";
import { StatusBadge } from "./StatusBadge";

interface VendorSecuritySectionProps {
  vendorId: string;
  vendorName: string;
  onUpdated: () => Promise<void>;
  onCreateCapa?: (prefill: CapaFormPrefill) => void;
}

const DEFAULT_POSTURE: VendorSecurityPostureInput = {
  iso_27001_certified: false,
  ens_certified_level: "none",
  soc2_type2_certified: false,
  cert_expiry_utc: null,
  supports_sso_mfa: false,
  pentest_last_12m: false,
  notes: "",
};

export function VendorSecuritySection({
  vendorId,
  vendorName,
  onUpdated,
  onCreateCapa,
}: VendorSecuritySectionProps) {
  const [form, setForm] = useState<VendorSecurityPostureInput>(DEFAULT_POSTURE);
  const [signals, setSignals] = useState<VendorSecuritySignal[]>([]);
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const res = await getVendorSecurityPosture(vendorId);
      if (res.security_posture) {
        setForm({
          iso_27001_certified: res.security_posture.iso_27001_certified,
          ens_certified_level: res.security_posture.ens_certified_level,
          soc2_type2_certified: res.security_posture.soc2_type2_certified,
          cert_expiry_utc: res.security_posture.cert_expiry_utc,
          supports_sso_mfa: res.security_posture.supports_sso_mfa,
          pentest_last_12m: res.security_posture.pentest_last_12m,
          notes: res.security_posture.notes,
        });
      }
      setSignals(res.security_signals);
    } catch {
      setSignals([]);
    }
  }, [vendorId]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setSavedMsg(null);
    try {
      const res = await saveVendorSecurityPosture(vendorId, form);
      setSignals(res.security_signals);
      setSavedMsg("Postura de seguridad guardada y sellada en el Libro Mayor.");
      await onUpdated();
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-4 text-xs">
      {signals.length > 0 && (
        <div className="space-y-2 rounded border border-[var(--border)] bg-[var(--bg)] p-3">
          <div className="flex items-center justify-between gap-2">
            <p className="font-heading text-xs font-bold text-[var(--text-primary)]">
              Alertas Art. 28.1 / NIS2 Art. 21.2.d ({signals.length})
            </p>
            {onCreateCapa && (
              <button
                type="button"
                onClick={() =>
                  onCreateCapa({
                    source_module: "nis2",
                    source_entity_id: vendorId,
                    title: `Reforzar postura de seguridad NIS2 de ${vendorName}`,
                    severity: signals.some((s) => s.severity === "critical") ? "critical" : "high",
                    owner_role: "CISO",
                  })
                }
                className="cursor-pointer rounded border border-[var(--critical)] px-2 py-0.5 text-[11px] font-medium text-[var(--critical)]"
              >
                Crear CAPA
              </button>
            )}
          </div>
          {signals.map((sig, idx) => (
            <div key={`${sig.rule_triggered}-${idx}`} className="flex items-start gap-2 text-[11px]">
              <StatusBadge tone={sig.severity === "critical" ? "critical" : sig.severity === "high" ? "warning" : "accent"}>
                {sig.rule_triggered}
              </StatusBadge>
              <span className="text-[var(--text-secondary)]">
                <strong className="text-[var(--text-primary)]">{sig.legal_ref}:</strong> {sig.explanation}
              </span>
            </div>
          ))}
        </div>
      )}

      <form onSubmit={(e) => void handleSubmit(e)} className="space-y-3 rounded border border-[var(--border)] p-3">
        <h3 className="font-heading text-xs font-bold text-[var(--text-primary)]">
          Certificaciones y controles de cadena de suministro (NIS2)
        </h3>
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
          <label className="flex items-center gap-2 rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-2 text-[11px]">
            <input
              type="checkbox"
              checked={form.iso_27001_certified}
              onChange={(e) => setForm((p) => ({ ...p, iso_27001_certified: e.target.checked }))}
            />
            ISO/IEC 27001 vigente
          </label>
          <label className="flex items-center gap-2 rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-2 text-[11px]">
            <input
              type="checkbox"
              checked={form.soc2_type2_certified}
              onChange={(e) => setForm((p) => ({ ...p, soc2_type2_certified: e.target.checked }))}
            />
            SOC 2 Type II vigente
          </label>
          <label className="flex items-center gap-2 rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-2 text-[11px]">
            <input
              type="checkbox"
              checked={form.supports_sso_mfa}
              onChange={(e) => setForm((p) => ({ ...p, supports_sso_mfa: e.target.checked }))}
            />
            Soporta SSO / MFA
          </label>
          <label className="flex items-center gap-2 rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-2 text-[11px]">
            <input
              type="checkbox"
              checked={form.pentest_last_12m}
              onChange={(e) => setForm((p) => ({ ...p, pentest_last_12m: e.target.checked }))}
            />
            Pentest en los últimos 12 meses
          </label>
        </div>

        <div className="grid grid-cols-2 gap-3">
          <label className="block text-[11px]">
            <span className="mb-1 block text-[var(--text-secondary)]">Certificación ENS</span>
            <select
              value={form.ens_certified_level}
              onChange={(e) =>
                setForm((p) => ({ ...p, ens_certified_level: e.target.value as ENSCertLevel }))
              }
              className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-[11px]"
            >
              <option value="none">Ninguna</option>
              <option value="basico">Básico</option>
              <option value="medio">Medio</option>
              <option value="alto">Alto</option>
            </select>
          </label>
          <label className="block text-[11px]">
            <span className="mb-1 block text-[var(--text-secondary)]">Caducidad certificado</span>
            <input
              type="date"
              value={(form.cert_expiry_utc ?? "").slice(0, 10)}
              onChange={(e) =>
                setForm((p) => ({ ...p, cert_expiry_utc: e.target.value || null }))
              }
              className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-[11px]"
            />
          </label>
        </div>

        <textarea
          rows={2}
          value={form.notes}
          onChange={(e) => setForm((p) => ({ ...p, notes: e.target.value }))}
          placeholder="Evidencias o referencias de auditoría..."
          className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-[11px]"
        />

        {savedMsg && <p className="text-[11px] text-[var(--ok)]">{savedMsg}</p>}
        <button
          type="submit"
          disabled={saving}
          className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)]"
        >
          {saving ? "Guardando..." : "Guardar postura NIS2"}
        </button>
      </form>
    </div>
  );
}
