import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

import { fetchWorkspacesOverview } from "../api/workspacesClient";
import { AnnualReportAndDiffSection } from "../components/AnnualReportAndDiffSection";
import { DeadlineRadarCard } from "../components/DeadlineRadarCard";
import { DpoOpinionsPanel } from "../components/DpoOpinionsPanel";
import { EvidenceVaultPanel } from "../components/EvidenceVaultPanel";
import { MultiWorkspacePanel } from "../components/MultiWorkspacePanel";
import { Tooltip } from "../components/Tooltip";
import type { DPOOpinion } from "../types/opinions";

const SAMPLE_OPINION: DPOOpinion = {
  opinion_id: "DIC-001",
  opinion_date: "2026-11-10",
  requesting_department: "Marketing",
  subject: "Transferencia internacional sin medidas suplementarias",
  linked_rat_ids: ["RAT-003"],
  linked_vendor_ids: ["VND-003"],
  risk_level: "high",
  dpo_recommendation: "Suspender la transferencia hasta completar TIA.",
  legal_reference: "Arts. 44-49 RGPD",
  management_decision: "rejected_risk_assumed",
  management_decision_date: "2026-11-12",
  management_rationale: "Dirección asume el riesgo temporalmente.",
  created_at_utc: "2026-11-10T10:00:00+00:00",
  updated_at_utc: "2026-11-12T10:00:00+00:00",
  is_high_risk_assumed: true,
  requires_human_review: true,
};

describe("DataLedger v8.0.0 — Gobernanza Senior, Bóveda SHA-256 y Modo Consultoría", () => {
  it("renderiza DpoOpinionsPanel destacando riesgo asumido por Dirección", () => {
    const html = renderToStaticMarkup(
      <DpoOpinionsPanel
        opinions={[SAMPLE_OPINION]}
        loading={false}
        onRefresh={async () => {}}
      />,
    );
    expect(html).toContain("DIC-001");
    expect(html).toContain("Riesgo asumido (Dirección)");
    expect(html).toContain("Arts. 44-49 RGPD");
  });

  it("renderiza EvidenceVaultPanel con acción de verificación masiva", () => {
    const html = renderToStaticMarkup(<EvidenceVaultPanel activeWorkspace="demo" />);
    expect(html).toContain("Bóveda Local de Evidencias SHA-256");
    expect(html).toContain("Verificar integridad masiva");
  });

  it("renderiza AnnualReportAndDiffSection con controles Art. 38.3 y Diff", () => {
    const html = renderToStaticMarkup(<AnnualReportAndDiffSection activeWorkspace="demo" />);
    expect(html).toContain("Memoria Anual del DPO");
    expect(html).toContain("Comparador de Auditorías (Diff)");
    expect(html).toContain("Art. 38.3 RGPD");
  });

  it("renderiza MultiWorkspacePanel en Modo Consultoría", () => {
    const html = renderToStaticMarkup(
      <MultiWorkspacePanel activeWorkspace="demo" onSelectWorkspace={async () => {}} />,
    );
    expect(html).toContain("Panel Multi-Workspace");
    expect(html).toContain("Modo DPO Externo");
  });

  it("consulta /api/v1/workspaces/overview en fetchWorkspacesOverview", async () => {
    const spy = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          rules_version: "1.0.0",
          active_workspace: "demo",
          total_workspaces: 1,
          client_workspaces_count: 0,
          total_critical_alerts: 2,
          avg_client_compliance_pct: 75.0,
          workspaces: [],
          requires_human_review: true,
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );
    const data = await fetchWorkspacesOverview();
    expect(data.total_workspaces).toBe(1);
    expect(spy).toHaveBeenCalledWith(expect.stringContaining("/api/v1/workspaces/overview"));
    spy.mockRestore();
  });

  it("renderiza Tooltip inferior con z-[9999] y DeadlineRadarCard colapsado por defecto", () => {
    const tipHtml = renderToStaticMarkup(
      <Tooltip label="Bloquear sesión" placement="bottom" align="right">
        <button type="button">Lock</button>
      </Tooltip>,
    );
    expect(tipHtml).toContain("top-[calc(100%+6px)]");
    expect(tipHtml).toContain("z-[9999]");
    expect(tipHtml).toContain("right-0");

    const radarHtml = renderToStaticMarkup(<DeadlineRadarCard onNavigate={() => {}} />);
    expect(radarHtml).toContain('aria-expanded="false"');
    expect(radarHtml).toContain("Radar de Vencimientos (30 días)");
    expect(radarHtml).toContain("Exportar .ics");
  });
});
