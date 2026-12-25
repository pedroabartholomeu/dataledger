import { afterEach, describe, expect, it, vi } from "vitest";

import { getLineageGraph } from "./lineageClient";
import type { LineageGraph } from "../types/lineage";
import {
  buildStandaloneSvgExport,
  computeBlastRadius,
  computeSvgLayout,
  filterLineageGraph,
} from "../utils/lineageGraph";

const sampleGraph: LineageGraph = {
  rules_version: "1.0.0",
  requires_human_review: true,
  nodes: [
    {
      id: "RAT-001",
      column: 1,
      node_type: "rat",
      label: "Historiales & Clínicos",
      subtitle: "RAT-001 · Médica",
      risk_level: "high",
      alerts: ["IA alto riesgo (Anexo III)"],
      metadata: { dpia_outcome: "dpia_required", ai_act_risk_tier: "high_risk" },
    },
    {
      id: "RAT-003",
      column: 1,
      node_type: "rat",
      label: "Newsletter",
      subtitle: "RAT-003 · Marketing",
      risk_level: "critical",
      alerts: ["1 señal(es) crítica(s) Art. 32"],
      metadata: { dpia_outcome: null, ai_act_risk_tier: null },
    },
    {
      id: "VND-001",
      column: 2,
      node_type: "vendor",
      label: "CloudEU",
      subtitle: "VND-001 · IE",
      risk_level: "low",
      alerts: [],
      metadata: { dpa_status: "signed" },
    },
    {
      id: "VND-003",
      column: 2,
      node_type: "vendor",
      label: "MailBlast LLC",
      subtitle: "VND-003 · US",
      risk_level: "critical",
      alerts: ["DPA ausente (Art. 28.3)", "TIA bloqueada / suspendida (Schrems II)"],
      metadata: { dpa_status: "missing" },
    },
    {
      id: "SUB-VND-003-01",
      column: 3,
      node_type: "subprocessor",
      label: "AdTracker Inc.",
      subtitle: "US · Analítica",
      risk_level: "high",
      alerts: ["Ubicado en tercer país sin adecuación (US)"],
      metadata: { vendor_id: "VND-003", country: "US" },
    },
    {
      id: "COUNTRY-IE",
      column: 4,
      node_type: "country",
      label: "IE",
      subtitle: "EEE (libre flujo)",
      risk_level: "low",
      alerts: [],
      metadata: { country_code: "IE", tier: "eea" },
    },
    {
      id: "COUNTRY-US",
      column: 4,
      node_type: "country",
      label: "US",
      subtitle: "Tercer país sin adecuación",
      risk_level: "high",
      alerts: ["Jurisdicción fuera EEE sin adecuación (US)"],
      metadata: { country_code: "US", tier: "non_adequate_third_country" },
    },
  ],
  edges: [
    {
      id: "RAT-001->VND-001",
      source: "RAT-001",
      target: "VND-001",
      relation: "uses_processor",
      is_international_transfer: false,
      risk_level: "high",
    },
    {
      id: "VND-001->COUNTRY-IE",
      source: "VND-001",
      target: "COUNTRY-IE",
      relation: "processes_in_country",
      is_international_transfer: false,
      risk_level: "low",
    },
    {
      id: "RAT-003->VND-003",
      source: "RAT-003",
      target: "VND-003",
      relation: "uses_processor",
      is_international_transfer: true,
      risk_level: "critical",
    },
    {
      id: "VND-003->SUB-VND-003-01",
      source: "VND-003",
      target: "SUB-VND-003-01",
      relation: "delegates_subprocessor",
      is_international_transfer: true,
      risk_level: "critical",
    },
    {
      id: "SUB-VND-003-01->COUNTRY-US",
      source: "SUB-VND-003-01",
      target: "COUNTRY-US",
      relation: "processes_in_country",
      is_international_transfer: true,
      risk_level: "high",
    },
  ],
  summary: {
    rat_count: 2,
    vendor_count: 2,
    subprocessor_count: 1,
    country_count: 2,
    total_edges: 5,
    international_transfer_edges: 3,
    alert_nodes_count: 5,
    alert_flows_count: 4,
  },
};

describe("lineageClient and graph utils", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("fetches lineage graph from /api/v1/lineage/graph", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          module: "lineage",
          rules_version: "1.0.0",
          deterministic_engine: true,
          data: sampleGraph,
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );
    const res = await getLineageGraph();
    expect(res.data.summary.total_edges).toBe(5);
    expect(fetchSpy).toHaveBeenCalledWith("http://127.0.0.1:8000/api/v1/lineage/graph");
  });

  it("filters graph across all 4 modes preserving connected chains", () => {
    expect(filterLineageGraph(sampleGraph, "all").nodes).toHaveLength(7);

    const nonEea = filterLineageGraph(sampleGraph, "non_eea");
    expect(nonEea.nodes.map((n) => n.id)).toContain("RAT-003");
    expect(nonEea.nodes.map((n) => n.id)).toContain("COUNTRY-US");
    expect(nonEea.nodes.map((n) => n.id)).not.toContain("COUNTRY-IE");

    const aiDpia = filterLineageGraph(sampleGraph, "ai_dpia");
    expect(aiDpia.nodes.map((n) => n.id)).toContain("RAT-001");
    expect(aiDpia.nodes.map((n) => n.id)).toContain("VND-001");
    expect(aiDpia.nodes.map((n) => n.id)).not.toContain("RAT-003");

    const alerts = filterLineageGraph(sampleGraph, "alerts");
    expect(alerts.nodes.map((n) => n.id)).toContain("VND-003");
  });

  it("computes upstream and downstream blast radius", () => {
    const blast = computeBlastRadius(sampleGraph, "VND-003");
    expect(blast.affectedRats.map((n) => n.id)).toEqual(["RAT-003"]);
    expect(blast.affectedCountries.map((n) => n.id)).toEqual(["COUNTRY-US"]);
    expect(blast.connectedNodeIds.has("SUB-VND-003-01")).toBe(true);
    expect(blast.connectedNodeIds.has("VND-001")).toBe(false);
    expect(blast.aggregatedAlerts.length).toBeGreaterThanOrEqual(3);
  });

  it("computes 4-column layout and exports standalone SVG without CSS vars", () => {
    const layout = computeSvgLayout(sampleGraph.nodes);
    expect(layout.width).toBe(1120);
    expect(layout.positions["RAT-001"].x).toBeLessThan(layout.positions["VND-001"].x);
    expect(layout.positions["VND-003"].x).toBeLessThan(layout.positions["SUB-VND-003-01"].x);
    expect(layout.positions["SUB-VND-003-01"].x).toBeLessThan(layout.positions["COUNTRY-US"].x);

    const svg = buildStandaloneSvgExport(sampleGraph.nodes, sampleGraph.edges, "VND-003", false);
    expect(svg).toContain("<svg xmlns=");
    expect(svg).toContain("Historiales &amp; Clínicos");
    expect(svg).not.toContain("var(--");
  });
});
