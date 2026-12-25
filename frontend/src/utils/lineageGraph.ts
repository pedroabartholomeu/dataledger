import type {
  LineageEdge,
  LineageFilterMode,
  LineageGraph,
  LineageNode,
  LineageRiskLevel,
} from "../types/lineage";

export interface PositionedNode {
  node: LineageNode;
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface SvgLayout {
  width: number;
  height: number;
  positions: Record<string, PositionedNode>;
  columnHeaders: { column: 1 | 2 | 3 | 4; label: string; x: number }[];
}

export interface BlastRadiusResult {
  connectedNodeIds: Set<string>;
  connectedEdgeIds: Set<string>;
  affectedRats: LineageNode[];
  affectedVendors: LineageNode[];
  affectedCountries: LineageNode[];
  aggregatedAlerts: string[];
}

const COLUMN_X: Record<1 | 2 | 3 | 4, number> = {
  1: 24,
  2: 308,
  3: 592,
  4: 876,
};

const NODE_WIDTH = 216;
const NODE_HEIGHT = 66;
const ROW_STEP = 86;
const TOP_OFFSET = 58;

export const COLUMN_LABELS: Record<1 | 2 | 3 | 4, string> = {
  1: "1. Tratamientos RAT",
  2: "2. Proveedores Art. 28",
  3: "3. Subencargados",
  4: "4. Jurisdicciones",
};

function collectConnectedFromSeeds(
  edges: LineageEdge[],
  seeds: Set<string>,
): { nodeIds: Set<string>; edgeIds: Set<string> } {
  const incoming = new Map<string, LineageEdge[]>();
  const outgoing = new Map<string, LineageEdge[]>();
  for (const edge of edges) {
    const out = outgoing.get(edge.source) ?? [];
    out.push(edge);
    outgoing.set(edge.source, out);

    const inc = incoming.get(edge.target) ?? [];
    inc.push(edge);
    incoming.set(edge.target, inc);
  }

  const nodeIds = new Set<string>(seeds);
  const edgeIds = new Set<string>();

  const upQueue = [...seeds];
  const upSeen = new Set<string>(seeds);
  while (upQueue.length > 0) {
    const cur = upQueue.shift()!;
    for (const edge of incoming.get(cur) ?? []) {
      edgeIds.add(edge.id);
      nodeIds.add(edge.source);
      if (!upSeen.has(edge.source)) {
        upSeen.add(edge.source);
        upQueue.push(edge.source);
      }
    }
  }

  const downQueue = [...seeds];
  const downSeen = new Set<string>(seeds);
  while (downQueue.length > 0) {
    const cur = downQueue.shift()!;
    for (const edge of outgoing.get(cur) ?? []) {
      edgeIds.add(edge.id);
      nodeIds.add(edge.target);
      if (!downSeen.has(edge.target)) {
        downSeen.add(edge.target);
        downQueue.push(edge.target);
      }
    }
  }

  return { nodeIds, edgeIds };
}

export function filterLineageGraph(
  graph: LineageGraph,
  mode: LineageFilterMode,
): { nodes: LineageNode[]; edges: LineageEdge[] } {
  if (mode === "all") {
    return { nodes: graph.nodes, edges: graph.edges };
  }

  const seeds = new Set<string>();
  if (mode === "alerts") {
    for (const node of graph.nodes) {
      if (node.alerts.length > 0 || node.risk_level === "high" || node.risk_level === "critical") {
        seeds.add(node.id);
      }
    }
  } else if (mode === "non_eea") {
    for (const edge of graph.edges) {
      if (edge.is_international_transfer) {
        seeds.add(edge.source);
        seeds.add(edge.target);
      }
    }
    for (const node of graph.nodes) {
      if (node.node_type === "country" && node.metadata.tier !== "eea") {
        seeds.add(node.id);
      }
    }
  } else if (mode === "ai_dpia") {
    for (const node of graph.nodes) {
      if (node.node_type !== "rat") {
        continue;
      }
      const dpia = node.metadata.dpia_outcome;
      const aiTier = node.metadata.ai_act_risk_tier;
      if (
        dpia === "dpia_required" ||
        (typeof aiTier === "string" && aiTier.length > 0 && aiTier !== "not_applicable")
      ) {
        seeds.add(node.id);
      }
    }
  }

  const { nodeIds } = collectConnectedFromSeeds(graph.edges, seeds);
  const nodes = graph.nodes.filter((n) => nodeIds.has(n.id));
  const edges = graph.edges.filter((e) => nodeIds.has(e.source) && nodeIds.has(e.target));
  return { nodes, edges };
}

export function computeBlastRadius(
  graph: LineageGraph,
  selectedNodeId: string,
): BlastRadiusResult {
  const { nodeIds, edgeIds } = collectConnectedFromSeeds(graph.edges, new Set([selectedNodeId]));
  const connectedNodes = graph.nodes.filter((n) => nodeIds.has(n.id));

  const alertsSet = new Set<string>();
  for (const node of connectedNodes) {
    for (const alert of node.alerts) {
      alertsSet.add(`${node.id}: ${alert}`);
    }
  }

  return {
    connectedNodeIds: nodeIds,
    connectedEdgeIds: edgeIds,
    affectedRats: connectedNodes.filter((n) => n.node_type === "rat"),
    affectedVendors: connectedNodes.filter((n) => n.node_type === "vendor"),
    affectedCountries: connectedNodes.filter((n) => n.node_type === "country"),
    aggregatedAlerts: [...alertsSet],
  };
}

export function computeSvgLayout(nodes: LineageNode[]): SvgLayout {
  const cols: Record<1 | 2 | 3 | 4, LineageNode[]> = { 1: [], 2: [], 3: [], 4: [] };
  for (const node of nodes) {
    cols[node.column].push(node);
  }
  const positions: Record<string, PositionedNode> = {};
  let maxPerCol = 1;

  for (const col of [1, 2, 3, 4] as const) {
    const list = cols[col];
    maxPerCol = Math.max(maxPerCol, list.length);
    list.forEach((node, idx) => {
      positions[node.id] = {
        node,
        x: COLUMN_X[col],
        y: TOP_OFFSET + idx * ROW_STEP,
        w: NODE_WIDTH,
        h: NODE_HEIGHT,
      };
    });
  }

  return {
    width: 1120,
    height: Math.max(320, maxPerCol * ROW_STEP + TOP_OFFSET + 28),
    positions,
    columnHeaders: ([1, 2, 3, 4] as const).map((column) => ({
      column,
      label: COLUMN_LABELS[column],
      x: COLUMN_X[column],
    })),
  };
}

export function buildBezierPath(src: PositionedNode, dst: PositionedNode): string {
  const x1 = src.x + src.w;
  const y1 = src.y + src.h / 2;
  const x2 = dst.x;
  const y2 = dst.y + dst.h / 2;
  const dx = Math.max(40, (x2 - x1) * 0.48);
  return `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`;
}

export function getRiskStrokeColor(risk: LineageRiskLevel, darkMode: boolean): string {
  if (risk === "critical") {
    return darkMode ? "#F87171" : "#DC2626";
  }
  if (risk === "high") {
    return darkMode ? "#FBBF24" : "#D97706";
  }
  if (risk === "medium") {
    return darkMode ? "#60A5FA" : "#2563EB";
  }
  return darkMode ? "#4ADE80" : "#16A34A";
}

function escapeXml(value: string): string {
  return value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&apos;");
}

function truncateLabel(text: string, maxLen: number): string {
  return text.length > maxLen ? `${text.slice(0, maxLen - 1)}…` : text;
}

export function buildStandaloneSvgExport(
  nodes: LineageNode[],
  edges: LineageEdge[],
  selectedNodeId: string | null,
  darkMode: boolean,
): string {
  const layout = computeSvgLayout(nodes);
  const bg = darkMode ? "#121316" : "#F7F6F2";
  const cardBg = darkMode ? "#1C1E22" : "#FFFFFF";
  const borderDefault = darkMode ? "#2E3238" : "#E5E3DC";
  const textPrimary = darkMode ? "#F3F4F6" : "#121316";
  const textSecondary = darkMode ? "#9CA3AF" : "#5C6066";

  const blast = selectedNodeId
    ? computeBlastRadius(
        { rules_version: "1.0.0", nodes, edges, summary: { rat_count: 0, vendor_count: 0, subprocessor_count: 0, country_count: 0, total_edges: 0, international_transfer_edges: 0, alert_nodes_count: 0, alert_flows_count: 0 }, requires_human_review: true },
        selectedNodeId,
      )
    : null;

  const parts: string[] = [
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${layout.width} ${layout.height}" width="${layout.width}" height="${layout.height}" font-family="Poppins, Segoe UI, sans-serif">`,
    `<rect width="${layout.width}" height="${layout.height}" fill="${bg}" />`,
  ];

  for (const col of layout.columnHeaders) {
    parts.push(
      `<text x="${col.x}" y="30" font-size="11" font-weight="600" fill="${textSecondary}">${escapeXml(col.label.toUpperCase())}</text>`,
    );
  }

  for (const edge of edges) {
    const src = layout.positions[edge.source];
    const dst = layout.positions[edge.target];
    if (!src || !dst) {
      continue;
    }
    const dim = blast && !blast.connectedEdgeIds.has(edge.id) ? 0.18 : 0.9;
    const stroke = getRiskStrokeColor(edge.risk_level, darkMode);
    const dash = edge.is_international_transfer ? ' stroke-dasharray="5 4"' : "";
    parts.push(
      `<path d="${buildBezierPath(src, dst)}" fill="none" stroke="${stroke}" stroke-width="${edge.risk_level === "critical" ? 2.4 : 1.7}" opacity="${dim}"${dash} />`,
    );
  }

  for (const item of Object.values(layout.positions)) {
    const { node, x, y, w, h } = item;
    const dim = blast && !blast.connectedNodeIds.has(node.id) ? 0.22 : 1;
    const stroke =
      selectedNodeId === node.id || node.risk_level === "critical" || node.risk_level === "high"
        ? getRiskStrokeColor(node.risk_level, darkMode)
        : borderDefault;
    parts.push(`<g opacity="${dim}">`);
    parts.push(
      `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="6" fill="${cardBg}" stroke="${stroke}" stroke-width="${selectedNodeId === node.id ? 2.2 : 1.2}" />`,
    );
    parts.push(
      `<text x="${x + 10}" y="${y + 24}" font-size="11.5" font-weight="600" fill="${textPrimary}">${escapeXml(truncateLabel(node.label, 27))}</text>`,
    );
    parts.push(
      `<text x="${x + 10}" y="${y + 42}" font-size="9.5" fill="${textSecondary}">${escapeXml(truncateLabel(node.subtitle, 32))}</text>`,
    );
    if (node.alerts.length > 0) {
      parts.push(
        `<text x="${x + 10}" y="${y + 57}" font-size="9" font-weight="600" fill="${getRiskStrokeColor(node.risk_level, darkMode)}">${node.alerts.length} alerta(s)</text>`,
      );
    }
    parts.push("</g>");
  }

  parts.push("</svg>");
  return parts.join("\n");
}
