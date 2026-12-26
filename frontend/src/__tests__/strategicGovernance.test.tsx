import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, describe, expect, it, vi } from "vitest";

import { fetchCrosswalkMatrix } from "../api/crosswalkClient";
import { simulateEdpbFine } from "../api/fineEstimatorClient";
import { listPrivacyGateAssessments } from "../api/privacyGateClient";
import { CrosswalkPanel } from "../components/CrosswalkPanel";
import { ExecutivePulseView } from "../components/ExecutivePulseView";
import { FineEstimatorPanel } from "../components/FineEstimatorPanel";
import { PrivacyGatePanel } from "../components/PrivacyGatePanel";
import { TopBar } from "../components/TopBar";
import { getViewMeta, NAV_SECTIONS } from "../utils/navigation";

describe("Strategic Governance v7.0 navigation, API clients & SSR views", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("registers privacy_gate, fine_estimator and crosswalk under Gobierno y Dirección", () => {
    const gov = NAV_SECTIONS.find((s) => s.id === "governance");
    expect(gov).toBeDefined();
    expect(gov?.items.map((i) => i.id)).toEqual([
      "pulse",
      "opinions",
      "privacy_gate",
      "fine_estimator",
      "crosswalk",
    ]);
    expect(getViewMeta("privacy_gate").label).toContain("Privacy Gate");
    expect(getViewMeta("fine_estimator").label).toContain("CEPD");
    expect(getViewMeta("crosswalk").label).toContain("Multinormativa");
  });

  it("calls privacy gate, fine estimator and crosswalk endpoints", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/v1/privacy-gate/assessments")) {
        return new Response(
          JSON.stringify({ data: { items: [], total: 0, pending_count: 0, hold_count: 0 } }),
          { status: 200 }
        );
      }
      if (url.includes("/api/v1/fine-estimator/simulate")) {
        return new Response(
          JSON.stringify({
            data: { estimation_id: null, legal_max_eur: 20000000, estimated_mid_eur: 100000 },
          }),
          { status: 200 }
        );
      }
      return new Response(
        JSON.stringify({
          data: {
            rules_version: "1.0.0",
            evaluated_at_utc: "2026-12-25T18:00:00Z",
            overall_coverage_pct: 70,
            framework_scores: [],
            controls: [],
            requires_human_review: true,
          },
        }),
        { status: 200 }
      );
    });

    const pg = await listPrivacyGateAssessments();
    expect(pg.total).toBe(0);

    const sim = await simulateEdpbFine({
      scenario_name: "Demo",
      infringement_tier: "art_83_5",
      annual_turnover_eur: 18000000,
      seriousness_level: "medium",
      aggravating: {
        intentional_or_gross_negligence: false,
        previous_infringements: false,
        delayed_or_omitted_aepd_notification: false,
        lack_of_dpa_or_invalid_transfer: false,
        affects_special_categories_or_minors: false,
        lack_of_cooperation: false,
      },
      mitigating: {
        prompt_mitigation_and_containment: false,
        proactive_voluntary_notification: false,
        certified_toms_and_encryption: false,
        full_cooperation_with_aepd: false,
        adherence_to_codes_or_certifications: false,
      },
    });
    expect(sim.legal_max_eur).toBe(20000000);

    const cw = await fetchCrosswalkMatrix();
    expect(cw.overall_coverage_pct).toBe(70);
    expect(fetchMock).toHaveBeenCalledTimes(3);
  });

  it("renders ExecutivePulseView, TopBar and v7.0 panels via SSR", () => {
    const pulseHtml = renderToStaticMarkup(
      <ExecutivePulseView
        loading={false}
        onNavigate={() => {}}
        analytics={{
          generated_on: "2026-12-25",
          rat_total_activities: 3,
          rat_critical_findings: 0,
          rat_validated_pct: 66.7,
          shadow_total_scans: 1,
          shadow_critical_findings: 0,
          shadow_pending_dispositions: 0,
          incidents_total_tickets: 1,
          incidents_urgent_clocks: 0,
          incidents_high_risk: 0,
          dsar_total_requests: 1,
          dsar_open_requests: 0,
          dsar_overdue_count: 0,
          dsar_sla_compliance_pct: 100,
          dsar_avg_resolution_days: 5,
          dsar_extension_rate_pct: 0,
          vendors_total: 2,
          vendors_dpa_gaps: 1,
          vendors_critical_signals: 1,
          vendors_rat_impacted: 1,
          privacy_gate_total: 2,
          privacy_gate_pending: 1,
          privacy_gate_hold: 1,
          framework_scores: [
            {
              framework: "RGPD",
              label: "RGPD (UE 2016/679)",
              coverage_pct: 72.5,
              covered_count: 8,
              partial_count: 4,
              gap_count: 2,
              applicable_total: 14,
            },
          ],
          department_bottlenecks: [],
        }}
      />
    );
    expect(pulseHtml).toContain("Cobertura Multinormativa");
    expect(pulseHtml).toContain("72.5%");
    expect(pulseHtml).toContain("pendientes de 2");

    const topBarHtml = renderToStaticMarkup(
      <TopBar
        activeView="pulse"
        health={null}
        connected={true}
        theme="light"
        exportingFormat={null}
        activeWorkspace="demo"
        workspaces={[]}
        onSwitchWorkspace={async () => {}}
        onCreateWorkspace={async () => {}}
        onDownloadWorkspaceBackup={async () => {}}
        onRestoreWorkspaceBackup={async () => {}}
        onShutdownServer={async () => {}}
        onToggleTheme={() => {}}
        onCreateNew={() => {}}
        onCreateIncident={() => {}}
        onCreateDsar={() => {}}
        onCreateVendor={() => {}}
        onCreateCapa={() => {}}
        onCreateTraining={() => {}}
        onOpenPrivacyGate={() => {}}
        onDownloadDossier={() => {}}
        downloadingDossier={false}
        onExport={() => {}}
      />
    );
    expect(topBarHtml).toContain("Privacy Gate");

    const pgHtml = renderToStaticMarkup(
      <PrivacyGatePanel connected={false} onDataChanged={() => {}} onNavigate={() => {}} />
    );
    expect(pgHtml).toContain("Privacy Gate");

    const fineHtml = renderToStaticMarkup(
      <FineEstimatorPanel connected={false} incidentIds={[]} ratIds={[]} />
    );
    expect(fineHtml).toContain("CEPD 04/2022");

    const cwHtml = renderToStaticMarkup(
      <CrosswalkPanel
        connected={false}
        onNavigate={() => {}}
        onCreateCapaFromCrosswalk={() => {}}
      />
    );
    expect(cwHtml).toContain("Compliance Crosswalk");
  });
});
