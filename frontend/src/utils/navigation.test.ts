import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

import { DsarPanel } from "../components/DsarPanel";
import { ExecutivePulseView } from "../components/ExecutivePulseView";
import { SidebarNav } from "../components/SidebarNav";
import type { PrivacyOpsExecutiveKPIs } from "../types/dsar";
import {
  DEFAULT_VIEW,
  NAV_SECTIONS,
  SIDEBAR_STORAGE_KEY,
  readSidebarCollapsed,
  writeSidebarCollapsed,
} from "./navigation";

const sampleKpis: PrivacyOpsExecutiveKPIs = {
  generated_on: "2026-12-25",
  rat_total_activities: 6,
  rat_critical_findings: 1,
  rat_validated_pct: 50.0,
  rat_dpia_required: 1,
  rat_dpia_pending_decisions: 1,
  rat_ai_act_prohibited: 0,
  rat_ai_act_high_risk: 1,
  rat_ai_act_fria_pending: 1,
  shadow_total_scans: 2,
  shadow_critical_findings: 1,
  shadow_pending_dispositions: 1,
  incidents_total_tickets: 3,
  incidents_urgent_clocks: 1,
  incidents_high_risk: 1,
  dsar_total_requests: 4,
  dsar_open_requests: 2,
  dsar_overdue_count: 1,
  dsar_sla_compliance_pct: 75.0,
  dsar_avg_resolution_days: 12.5,
  dsar_extension_rate_pct: 25.0,
  vendors_total: 2,
  vendors_dpa_gaps: 1,
  vendors_critical_signals: 1,
  vendors_rat_impacted: 2,
  vendors_tia_high_risk: 0,
  vendors_tia_blocked: 1,
  department_bottlenecks: [
    {
      department: "RRHH",
      total_requests: 2,
      open_requests: 1,
      overdue_count: 1,
      extended_count: 0,
      avg_resolution_days: 15.0,
      sla_compliance_pct: 50.0,
      is_bottleneck: true,
    },
  ],
};

describe("navigation config and layout views", () => {
  it("defines 5 sections with Pulso Ejecutivo as default view", () => {
    expect(NAV_SECTIONS).toHaveLength(5);
    expect(DEFAULT_VIEW).toBe("pulse");
  });

  it("persists sidebar collapsed preference in localStorage", () => {
    const store = new Map<string, string>();
    vi.stubGlobal("window", {
      localStorage: {
        getItem: (key: string) => store.get(key) ?? null,
        setItem: (key: string, val: string) => {
          store.set(key, val);
        },
      },
    });
    try {
      expect(readSidebarCollapsed()).toBe(false);
      writeSidebarCollapsed(true);
      expect(store.get(SIDEBAR_STORAGE_KEY)).toBe("1");
      expect(readSidebarCollapsed()).toBe(true);
    } finally {
      vi.unstubAllGlobals();
    }
  });

  it("renders SidebarNav in expanded (224px) and collapsed (64px) states", () => {
    const expanded = renderToStaticMarkup(
      createElement(SidebarNav, {
        activeView: "pulse",
        collapsed: false,
        theme: "light",
        onSelectView: () => {},
        onToggleCollapse: () => {},
      }),
    );
    expect(expanded).toContain("w-[224px]");
    expect(expanded).toContain("Gobierno y Dirección");
    expect(expanded).toContain("DataLedger");

    const collapsed = renderToStaticMarkup(
      createElement(SidebarNav, {
        activeView: "rat",
        collapsed: true,
        theme: "dark",
        onSelectView: () => {},
        onToggleCollapse: () => {},
      }),
    );
    expect(collapsed).toContain("w-[64px]");
    expect(collapsed).toContain("/dataledger-icon-dark.png");
    expect(collapsed).not.toContain("Gobierno y Dirección");
  });

  it("separates ExecutivePulseView and DsarPanel cleanly", () => {
    const pulseHtml = renderToStaticMarkup(
      createElement(ExecutivePulseView, {
        analytics: sampleKpis,
        loading: false,
        onNavigate: () => {},
      }),
    );
    expect(pulseHtml).toContain("Pulso Ejecutivo Privacy Ops (5 pilares)");
    expect(pulseHtml).toContain("Cuellos de botella por departamento");

    const dsarHtml = renderToStaticMarkup(
      createElement(DsarPanel, {
        requests: [],
        analytics: sampleKpis,
        loading: false,
        onInspect: () => {},
        onEdit: () => {},
        onDelete: async () => {},
        onCreateNew: () => {},
      }),
    );
    expect(dsarHtml).toContain("Cola de solicitudes ARSOPOL");
    expect(dsarHtml).not.toContain("Pulso Ejecutivo Privacy Ops (5 pilares)");
  });
});
