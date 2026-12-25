import { useCallback, useEffect, useState, type FormEvent } from "react";
import { WarningCircle } from "@phosphor-icons/react";

import { StatusBadge } from "./StatusBadge";

const API_BASE = import.meta.env.DEV ? "http://127.0.0.1:8000" : "";

export interface Art34ExemptionResult {
  eval_id: string;
  incident_id: string;
  outcome:
    | "exempt_art34_3_a_encryption"
    | "exempt_art34_3_b_subsequent_measures"
    | "communication_required_art34";
  availability_impact_warning: boolean;
  triggered_rules: string[];
  explanation: string;
  dpo_decision: "pending" | "confirmed_exempt" | "notify_subjects";
  dpo_rationale: string | null;
  decided_by: string | null;
  evaluated_at_utc: string;
}

interface IncidentArt34SectionProps {
  incidentId: string;
  onUpdated: () => Promise<void>;
}

const OUTCOME_META = {
  exempt_art34_3_a_encryption: { label: "Exento Art. 34.3.a (cifrado)", tone: "ok" },
  exempt_art34_3_b_subsequent_measures: { label: "Exento Art. 34.3.b (medidas)", tone: "accent" },
  communication_required_art34: { label: "Comunicar Art. 34", tone: "critical" },
} as const;

export function IncidentArt34Section({ incidentId, onUpdated }: IncidentArt34SectionProps) {
  const [items, setItems] = useState<Art34ExemptionResult[]>([]);
  const [dataEncrypted, setDataEncrypted] = useState(true);
  const [strength, setStrength] = useState<"none" | "weak_or_deprecated" | "strong_aes256_or_equivalent">(
    "strong_aes256_or_equivalent",
  );
  const [keysCompromised, setKeysCompromised] = useState(false);
  const [plaintextExfil, setPlaintextExfil] = useState(false);
  const [cleanBackup, setCleanBackup] = useState(false);
  const [subsequentMeasures, setSubsequentMeasures] = useState(false);
  const [note, setNote] = useState("");
  const [decision, setDecision] = useState<"confirmed_exempt" | "notify_subjects">("confirmed_exempt");
  const [rationale, setRationale] = useState("");
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    try {
      const res = await fetch(
        `${API_BASE}/api/v1/incidents/tickets/${encodeURIComponent(incidentId)}/art34-exemption`,
      );
      if (!res.ok) return;
      const json = (await res.json()) as { data: Art34ExemptionResult[] };
      setItems(json.data);
    } catch {
      setItems([]);
    }
  }, [incidentId]);

  useEffect(() => {
    void load();
  }, [load]);

  const latest = items[0] ?? null;

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const res = await fetch(
        `${API_BASE}/api/v1/incidents/tickets/${encodeURIComponent(incidentId)}/art34-exemption`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            data_encrypted: dataEncrypted,
            encryption_strength: strength,
            keys_or_credentials_compromised: keysCompromised,
            plaintext_exfiltration_possible: plaintextExfil,
            ransomware_clean_backup_available: cleanBackup,
            subsequent_measures_eliminate_high_risk: subsequentMeasures,
            technical_evidence_note: note,
          }),
        },
      );
      if (res.ok) {
        await load();
        await onUpdated();
      }
    } finally {
      setSaving(false);
    }
  };

  const handleDecision = async () => {
    if (!latest) return;
    setSaving(true);
    try {
      const res = await fetch(
        `${API_BASE}/api/v1/incidents/tickets/${encodeURIComponent(incidentId)}/art34-exemption/${encodeURIComponent(latest.eval_id)}/decision`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            dpo_decision: decision,
            dpo_rationale: rationale,
            decided_by: "DPO",
          }),
        },
      );
      if (res.ok) {
        setRationale("");
        await load();
        await onUpdated();
      }
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-4 text-xs">
      {latest && (
        <div className="space-y-2.5 rounded border border-[var(--border)] bg-[var(--bg)] p-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-mono font-semibold text-[var(--text-primary)]">{latest.eval_id}</span>
            <StatusBadge tone={OUTCOME_META[latest.outcome].tone}>
              {OUTCOME_META[latest.outcome].label}
            </StatusBadge>
          </div>
          {latest.availability_impact_warning && (
            <div className="flex items-start gap-2 rounded border border-[var(--warning)]/40 bg-[var(--warning)]/10 p-2 text-[11px] text-[var(--warning)]">
              <WarningCircle size={14} className="mt-0.5 shrink-0" aria-hidden="true" />
              <span>
                Advertencia de disponibilidad (R-EX34-02): sin copia limpia verificada puede subsistir la obligación de notificar Art. 33 a la AEPD.
              </span>
            </div>
          )}
          <p className="text-[11px] text-[var(--text-secondary)]">{latest.explanation}</p>
          <p className="text-[11px] text-[var(--text-secondary)]">
            Reglas: {latest.triggered_rules.join(", ")} · Decisión DPO:{" "}
            <strong className="text-[var(--text-primary)]">{latest.dpo_decision}</strong>
          </p>
          <div className="flex flex-wrap items-center gap-2 border-t border-[var(--border)] pt-2">
            <select
              value={decision}
              onChange={(e) => setDecision(e.target.value as "confirmed_exempt" | "notify_subjects")}
              className="rounded border border-[var(--border)] bg-[var(--surface)] px-2 py-1 text-[11px]"
            >
              <option value="confirmed_exempt">Confirmar exención</option>
              <option value="notify_subjects">Notificar a interesados</option>
            </select>
            <input
              type="text"
              value={rationale}
              onChange={(e) => setRationale(e.target.value)}
              placeholder="Motivación DPO..."
              className="min-w-0 flex-1 rounded border border-[var(--border)] bg-[var(--surface)] px-2 py-1 text-[11px]"
            />
            <button
              type="button"
              disabled={saving}
              onClick={() => void handleDecision()}
              className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-2.5 py-1 text-[11px] text-[var(--surface)]"
            >
              Registrar
            </button>
          </div>
        </div>
      )}

      <form onSubmit={(e) => void handleSubmit(e)} className="space-y-2.5 rounded border border-[var(--border)] p-3">
        <h3 className="font-heading text-xs font-bold text-[var(--text-primary)]">
          Nueva evaluación de exención (Art. 34.3.a / 34.3.b RGPD)
        </h3>
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
          <label className="flex items-center gap-1.5 text-[11px]">
            <input type="checkbox" checked={dataEncrypted} onChange={(e) => setDataEncrypted(e.target.checked)} />
            Datos cifrados en origen
          </label>
          <select
            value={strength}
            onChange={(e) =>
              setStrength(e.target.value as "none" | "weak_or_deprecated" | "strong_aes256_or_equivalent")
            }
            className="rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-[11px]"
          >
            <option value="strong_aes256_or_equivalent">Fuerte (AES-256 / equiv.)</option>
            <option value="weak_or_deprecated">Débil / obsoleto</option>
            <option value="none">Sin cifrado</option>
          </select>
          <label className="flex items-center gap-1.5 text-[11px]">
            <input
              type="checkbox"
              checked={keysCompromised}
              onChange={(e) => setKeysCompromised(e.target.checked)}
            />
            Claves o credenciales comprometidas
          </label>
          <label className="flex items-center gap-1.5 text-[11px]">
            <input
              type="checkbox"
              checked={plaintextExfil}
              onChange={(e) => setPlaintextExfil(e.target.checked)}
            />
            Posible exfiltración en claro
          </label>
          <label className="flex items-center gap-1.5 text-[11px]">
            <input
              type="checkbox"
              checked={cleanBackup}
              onChange={(e) => setCleanBackup(e.target.checked)}
            />
            Copia limpia verificada (ransomware)
          </label>
          <label className="flex items-center gap-1.5 text-[11px]">
            <input
              type="checkbox"
              checked={subsequentMeasures}
              onChange={(e) => setSubsequentMeasures(e.target.checked)}
            />
            Medidas ulteriores eliminan alto riesgo (34.3.b)
          </label>
        </div>
        <textarea
          rows={2}
          value={note}
          onChange={(e) => setNote(e.target.value)}
          placeholder="Evidencia técnica (sin PII)..."
          className="w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-[11px]"
        />
        <button
          type="submit"
          disabled={saving}
          className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)]"
        >
          {saving ? "Evaluando..." : "Evaluar exención Art. 34.3"}
        </button>
      </form>
    </div>
  );
}
