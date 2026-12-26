import { useCallback, useEffect, useState } from "react";
import { DownloadSimple, FloppyDisk } from "@phosphor-icons/react";

import {
  downloadFineEstimationPdf,
  fetchFinePrefill,
  listFineEstimations,
  saveFineEstimation,
  simulateEdpbFine,
} from "../api/fineEstimatorClient";
import type {
  AggravatingFactors,
  FineEstimationResult,
  FineSimulationInput,
  InfringementTier,
  MitigatingFactors,
  SeriousnessLevel,
} from "../types/fineEstimator";
import { AnimatedNumber } from "./AnimatedNumber";

interface FineEstimatorPanelProps {
  connected: boolean;
  incidentIds: string[];
  ratIds: string[];
}

const DEFAULT_AGG: AggravatingFactors = {
  intentional_or_gross_negligence: false,
  previous_infringements: false,
  delayed_or_omitted_aepd_notification: false,
  lack_of_dpa_or_invalid_transfer: false,
  affects_special_categories_or_minors: false,
  lack_of_cooperation: false,
};

const DEFAULT_MIT: MitigatingFactors = {
  prompt_mitigation_and_containment: false,
  proactive_voluntary_notification: false,
  certified_toms_and_encryption: false,
  full_cooperation_with_aepd: false,
  adherence_to_codes_or_certifications: false,
};

const AGG_LABELS: [keyof AggravatingFactors, string][] = [
  ["intentional_or_gross_negligence", "Intencionalidad o negligencia grave (+20%)"],
  ["previous_infringements", "Infracciones previas / reincidencia (+20%)"],
  ["delayed_or_omitted_aepd_notification", "Notificación tardía u omitida AEPD (+15%)"],
  ["lack_of_dpa_or_invalid_transfer", "Falta de DPA o transferencia inválida (+15%)"],
  ["affects_special_categories_or_minors", "Categorías especiales (Art. 9) o menores (+15%)"],
  ["lack_of_cooperation", "Falta de cooperación con la AEPD (+15%)"],
];

const MIT_LABELS: [keyof MitigatingFactors, string][] = [
  ["prompt_mitigation_and_containment", "Mitigación y contención inmediata (-15%)"],
  ["proactive_voluntary_notification", "Notificación proactiva transparente (-10%)"],
  ["certified_toms_and_encryption", "TOMs verificados y cifrado robusto (-15%)"],
  ["full_cooperation_with_aepd", "Cooperación plena con la AEPD (-10%)"],
  ["adherence_to_codes_or_certifications", "Códigos de conducta / certificaciones (-5%)"],
];

function fmtEur(n: number): string {
  return new Intl.NumberFormat("es-ES", {
    style: "currency",
    currency: "EUR",
    maximumFractionDigits: 0,
  }).format(n);
}

export function FineEstimatorPanel({
  connected,
  incidentIds,
  ratIds,
}: FineEstimatorPanelProps) {
  const [input, setInput] = useState<FineSimulationInput>({
    scenario_name: "Escenario de exposición RGPD",
    infringement_tier: "art_83_5",
    annual_turnover_eur: 18_000_000,
    seriousness_level: "medium",
    aggravating: { ...DEFAULT_AGG },
    mitigating: { ...DEFAULT_MIT },
    source_incident_id: "",
    source_activity_id: "",
  });
  const [result, setResult] = useState<FineEstimationResult | null>(null);
  const [history, setHistory] = useState<FineEstimationResult[]>([]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadHistory = useCallback(async () => {
    if (!connected) return;
    try {
      setHistory(await listFineEstimations());
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo cargar el historial.");
    }
  }, [connected]);

  useEffect(() => {
    void loadHistory();
  }, [loadHistory]);

  useEffect(() => {
    if (!connected) return;
    const timer = setTimeout(() => {
      void simulateEdpbFine({
        ...input,
        source_incident_id: input.source_incident_id || null,
        source_activity_id: input.source_activity_id || null,
      })
        .then(setResult)
        .catch((err) => setError(err instanceof Error ? err.message : "Error de simulación."));
    }, 150);
    return () => clearTimeout(timer);
  }, [connected, input]);

  const handlePrefill = async (incId: string, ratId: string) => {
    if (!incId && !ratId) return;
    setError(null);
    try {
      const pf = await fetchFinePrefill({
        source_incident_id: incId || undefined,
        source_activity_id: ratId || undefined,
      });
      setInput((prev) => ({
        ...prev,
        scenario_name: pf.scenario_name,
        seriousness_level: pf.seriousness_level,
        aggravating: pf.aggravating,
        mitigating: pf.mitigating,
        source_incident_id: incId,
        source_activity_id: ratId,
      }));
      if (pf.rationale_notes.length > 0) {
        setNotice(`Pre-relleno aplicado: ${pf.rationale_notes.join(" ")}`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo aplicar pre-relleno.");
    }
  };

  const handleSave = async () => {
    setSaving(true);
    setError(null);
    try {
      const saved = await saveFineEstimation({
        ...input,
        source_incident_id: input.source_incident_id || null,
        source_activity_id: input.source_activity_id || null,
      });
      setNotice(`Escenario ${saved.estimation_id} guardado y sellado en SHA-256.`);
      await loadHistory();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo guardar el escenario.");
    } finally {
      setSaving(false);
    }
  };

  const barPct = result ? Math.min(100, Math.max(2, result.pct_of_legal_cap)) : 0;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="font-heading text-base font-bold text-[var(--text-primary)]">
            Estimador de Exposición Sancionadora (CEPD 04/2022)
          </h2>
          <p className="text-xs text-[var(--text-secondary)]">
            Cálculo determinista en 5 pasos según el Art. 83 RGPD y los 7 tramos de facturación oficiales.
          </p>
        </div>
        <button
          type="button"
          disabled={saving || !result}
          onClick={() => void handleSave()}
          className="inline-flex cursor-pointer items-center gap-1.5 rounded bg-[var(--text-primary)] px-3 py-1.5 text-xs font-medium text-[var(--surface)] disabled:opacity-50"
        >
          <FloppyDisk size={14} aria-hidden="true" />
          {saving ? "Guardando..." : "Guardar escenario"}
        </button>
      </div>

      {error && (
        <div className="rounded border border-[var(--critical)] bg-[var(--surface)] px-3 py-2 text-xs text-[var(--critical)]">
          {error}
        </div>
      )}
      {notice && (
        <div className="rounded border border-[var(--ok)] bg-[var(--surface)] px-3 py-2 text-xs text-[var(--ok)]">
          {notice}
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <section className="space-y-3 rounded border border-[var(--border)] bg-[var(--surface)] p-4 lg:col-span-5">
          <div className="grid grid-cols-2 gap-2">
            <label className="text-xs">
              <span className="text-[var(--text-secondary)]">Pre-rellenar Incidente</span>
              <select
                value={input.source_incident_id ?? ""}
                onChange={(e) => {
                  const v = e.target.value;
                  setInput((prev) => ({ ...prev, source_incident_id: v }));
                  void handlePrefill(v, input.source_activity_id ?? "");
                }}
                className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-xs text-[var(--text-primary)]"
              >
                <option value="">Ninguno</option>
                {incidentIds.map((id) => (
                  <option key={id} value={id}>
                    {id}
                  </option>
                ))}
              </select>
            </label>
            <label className="text-xs">
              <span className="text-[var(--text-secondary)]">Pre-rellenar RAT</span>
              <select
                value={input.source_activity_id ?? ""}
                onChange={(e) => {
                  const v = e.target.value;
                  setInput((prev) => ({ ...prev, source_activity_id: v }));
                  void handlePrefill(input.source_incident_id ?? "", v);
                }}
                className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-xs text-[var(--text-primary)]"
              >
                <option value="">Ninguno</option>
                {ratIds.map((id) => (
                  <option key={id} value={id}>
                    {id}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <label className="block text-xs">
            <span className="text-[var(--text-secondary)]">Nombre del escenario</span>
            <input
              value={input.scenario_name}
              onChange={(e) => setInput({ ...input, scenario_name: e.target.value })}
              className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs text-[var(--text-primary)]"
            />
          </label>

          <div className="grid grid-cols-2 gap-2">
            <label className="text-xs">
              <span className="text-[var(--text-secondary)]">Marco legal</span>
              <select
                value={input.infringement_tier}
                onChange={(e) =>
                  setInput({ ...input, infringement_tier: e.target.value as InfringementTier })
                }
                className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-xs text-[var(--text-primary)]"
              >
                <option value="art_83_4">Art. 83.4 (10 M€ / 2%)</option>
                <option value="art_83_5">Art. 83.5 (20 M€ / 4%)</option>
              </select>
            </label>
            <label className="text-xs">
              <span className="text-[var(--text-secondary)]">Gravedad</span>
              <select
                value={input.seriousness_level}
                onChange={(e) =>
                  setInput({ ...input, seriousness_level: e.target.value as SeriousnessLevel })
                }
                className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-xs text-[var(--text-primary)]"
              >
                <option value="low">Baja (0–10%)</option>
                <option value="medium">Media (10–20%)</option>
                <option value="high">Alta (20–100%)</option>
              </select>
            </label>
          </div>

          <label className="block text-xs">
            <span className="text-[var(--text-secondary)]">Volumen de negocio anual (€)</span>
            <input
              type="number"
              min={0}
              step={500000}
              value={input.annual_turnover_eur}
              onChange={(e) =>
                setInput({ ...input, annual_turnover_eur: Math.max(0, Number(e.target.value) || 0) })
              }
              className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 font-mono text-xs tabular-nums text-[var(--text-primary)]"
            />
          </label>

          <div className="space-y-1 border-t border-[var(--border)] pt-2">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-[var(--critical)]">
              Agravantes (Art. 83.2)
            </p>
            {AGG_LABELS.map(([key, label]) => (
              <label key={key} className="flex cursor-pointer items-center gap-2 text-xs">
                <input
                  type="checkbox"
                  checked={input.aggravating[key]}
                  onChange={(e) =>
                    setInput({
                      ...input,
                      aggravating: { ...input.aggravating, [key]: e.target.checked },
                    })
                  }
                />
                <span className="text-[var(--text-primary)]">{label}</span>
              </label>
            ))}
          </div>

          <div className="space-y-1 border-t border-[var(--border)] pt-2">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-[var(--ok)]">
              Atenuantes (Art. 83.2)
            </p>
            {MIT_LABELS.map(([key, label]) => (
              <label key={key} className="flex cursor-pointer items-center gap-2 text-xs">
                <input
                  type="checkbox"
                  checked={input.mitigating[key]}
                  onChange={(e) =>
                    setInput({
                      ...input,
                      mitigating: { ...input.mitigating, [key]: e.target.checked },
                    })
                  }
                />
                <span className="text-[var(--text-primary)]">{label}</span>
              </label>
            ))}
          </div>
        </section>

        <section className="space-y-4 lg:col-span-7">
          {result && (
            <div className="space-y-4 rounded border border-[var(--border)] bg-[var(--surface)] p-4">
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div className="card-interactive rounded border border-[var(--border)] bg-[var(--bg)] p-3">
                  <p className="text-[11px] text-[var(--text-secondary)]">Exposición mínima</p>
                  <p className="mt-1 font-heading text-lg font-bold tabular-nums text-[var(--text-primary)]">
                    <AnimatedNumber value={result.estimated_min_eur} format={fmtEur} />
                  </p>
                </div>
                <div className="card-interactive rounded border border-[var(--text-primary)] bg-[var(--bg)] p-3">
                  <p className="text-[11px] text-[var(--text-secondary)]">Punto medio estimado</p>
                  <p className="mt-1 font-heading text-lg font-bold tabular-nums text-[var(--text-primary)]">
                    <AnimatedNumber value={result.estimated_mid_eur} format={fmtEur} />
                  </p>
                </div>
                <div className="card-interactive rounded border border-[var(--border)] bg-[var(--bg)] p-3">
                  <p className="text-[11px] text-[var(--text-secondary)]">Exposición máxima</p>
                  <p className="mt-1 font-heading text-lg font-bold tabular-nums text-[var(--text-primary)]">
                    <AnimatedNumber value={result.estimated_max_eur} format={fmtEur} />
                  </p>
                </div>
              </div>

              <div>
                <div className="flex items-center justify-between text-xs">
                  <span className="text-[var(--text-secondary)]">
                    % respecto al techo legal ({fmtEur(result.legal_max_eur)}) · Multiplicador{" "}
                    <span className="font-mono font-semibold tabular-nums">
                      {result.adjustment_multiplier.toFixed(2)}x
                    </span>
                  </span>
                  <span className="font-mono font-bold tabular-nums text-[var(--text-primary)]">
                    <AnimatedNumber value={result.pct_of_legal_cap} format={(v) => `${v.toFixed(2)}%`} />
                  </span>
                </div>
                <div className="mt-1.5 h-2.5 w-full overflow-hidden rounded bg-[var(--bg)]">
                  <div
                    className="h-full bg-[var(--text-primary)] transition-all"
                    style={{ width: `${barPct}%` }}
                  />
                </div>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-[var(--border)] text-[11px] text-[var(--text-secondary)]">
                    <tr>
                      <th className="py-1.5 pr-2">Paso</th>
                      <th className="py-1.5 pr-2">Concepto</th>
                      <th className="py-1.5 text-right">Medio</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border)]">
                    {result.step_breakdown.map((s) => (
                      <tr key={s.rule_id}>
                        <td className="py-2 pr-2 font-mono text-[11px] text-[var(--text-secondary)]">
                          {s.rule_id}
                        </td>
                        <td className="py-2 pr-2">
                          <p className="font-medium text-[var(--text-primary)]">{s.title}</p>
                          <p className="text-[11px] text-[var(--text-secondary)]">{s.detail}</p>
                        </td>
                        <td className="py-2 text-right font-mono tabular-nums text-[var(--text-primary)]">
                          {fmtEur(s.mid_eur)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <p className="rounded border border-[var(--border)] bg-[var(--bg)] p-2.5 text-[11px] text-[var(--text-secondary)]">
                {result.disclaimer}
              </p>
            </div>
          )}

          <div className="rounded border border-[var(--border)] bg-[var(--surface)] p-4">
            <h3 className="font-heading text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)]">
              Escenarios guardados ({history.length})
            </h3>
            {history.length === 0 ? (
              <p className="mt-2 text-xs text-[var(--text-secondary)]">
                Guarda una simulación para generar su informe PDF para Dirección/CFO.
              </p>
            ) : (
              <div className="mt-2 divide-y divide-[var(--border)]">
                {history.map((item) => (
                  <div key={item.estimation_id} className="flex items-center justify-between gap-2 py-2 text-xs">
                    <div className="min-w-0">
                      <span className="font-mono text-[11px] text-[var(--text-secondary)]">
                        {item.estimation_id}
                      </span>{" "}
                      <span className="font-medium text-[var(--text-primary)]">
                        {item.input_snapshot.scenario_name}
                      </span>
                    </div>
                    <div className="flex shrink-0 items-center gap-3">
                      <span className="font-mono font-semibold tabular-nums text-[var(--text-primary)]">
                        {fmtEur(item.estimated_mid_eur)}
                      </span>
                      {item.estimation_id && (
                        <button
                          type="button"
                          onClick={() => void downloadFineEstimationPdf(item.estimation_id!)}
                          className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1 text-[11px]"
                        >
                          <DownloadSimple size={12} />
                          PDF
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
