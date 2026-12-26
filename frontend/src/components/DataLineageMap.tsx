import { useMemo, useState } from "react";
import { DownloadSimple, Warning, X } from "@phosphor-icons/react";

import type { LineageFilterMode, LineageGraph, LineageRiskLevel } from "../types/lineage";
import {
  buildBezierPath,
  buildStandaloneSvgExport,
  computeBlastRadius,
  computeSvgLayout,
  filterLineageGraph,
  getRiskStrokeColor,
} from "../utils/lineageGraph";
import { StatusBadge, type BadgeTone } from "./StatusBadge";

interface DataLineageMapProps {
  graph: LineageGraph | null;
  loading: boolean;
  darkMode: boolean;
  onInspectRat: (ratId: string) => void;
  onInspectVendor: (vendorId: string) => void;
}

const FILTER_OPTIONS: { value: LineageFilterMode; label: string }[] = [
  { value: "all", label: "Todos" },
  { value: "alerts", label: "Solo con alertas" },
  { value: "non_eea", label: "Transferencias fuera del EEE" },
  { value: "ai_dpia", label: "Con IA / EIPD" },
];

const RISK_BADGE_MAP: Record<LineageRiskLevel, { label: string; tone: BadgeTone }> = {
  critical: { label: "Crítico", tone: "critical" },
  high: { label: "Alto", tone: "warning" },
  medium: { label: "Medio", tone: "accent" },
  low: { label: "Bajo", tone: "ok" },
};

function truncate(text: string, maxLen: number): string {
  return text.length > maxLen ? `${text.slice(0, maxLen - 1)}…` : text;
}

export function DataLineageMap({
  graph,
  loading,
  darkMode,
  onInspectRat,
  onInspectVendor,
}: DataLineageMapProps) {
  const [filterMode, setFilterMode] = useState<LineageFilterMode>("all");
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);

  const filtered = useMemo(() => {
    if (!graph) {
      return { nodes: [], edges: [] };
    }
    return filterLineageGraph(graph, filterMode);
  }, [graph, filterMode]);

  const layout = useMemo(() => computeSvgLayout(filtered.nodes), [filtered.nodes]);

  const blast = useMemo(() => {
    if (!graph || !selectedNodeId) {
      return null;
    }
    const stillVisible = filtered.nodes.some((n) => n.id === selectedNodeId);
    if (!stillVisible) {
      return null;
    }
    return computeBlastRadius(
      { ...graph, nodes: filtered.nodes, edges: filtered.edges },
      selectedNodeId,
    );
  }, [graph, filtered, selectedNodeId]);

  const selectedNode = useMemo(
    () => (selectedNodeId ? filtered.nodes.find((n) => n.id === selectedNodeId) ?? null : null),
    [filtered.nodes, selectedNodeId],
  );

  const handleDownloadSvg = () => {
    if (filtered.nodes.length === 0) {
      return;
    }
    const svgContent = buildStandaloneSvgExport(
      filtered.nodes,
      filtered.edges,
      selectedNode ? selectedNode.id : null,
      darkMode,
    );
    const blob = new Blob([svgContent], { type: "image/svg+xml;charset=utf-8" });
    const url = window.URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "mapa_flujo_datos_dataledger.svg";
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    window.URL.revokeObjectURL(url);
  };

  if (loading && !graph) {
    return (
      <section className="rounded border border-[var(--border)] bg-[var(--surface)] p-4">
        <div className="h-72 w-full animate-pulse rounded bg-[var(--border)]/60" />
      </section>
    );
  }

  return (
    <div className="space-y-4">
      <section className="rounded border border-[var(--border)] bg-[var(--surface)]">
        <div className="flex flex-col gap-3 border-b border-[var(--border)] p-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap items-center gap-1.5" role="group" aria-label="Filtrar mapa de flujos">
            {FILTER_OPTIONS.map((opt) => {
              const active = filterMode === opt.value;
              return (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => {
                    setFilterMode(opt.value);
                    setSelectedNodeId(null);
                  }}
                  className={`cursor-pointer rounded border px-2.5 py-1 text-xs font-medium transition-colors ${
                    active
                      ? "border-[var(--text-primary)] bg-[var(--text-primary)] text-[var(--surface)]"
                      : "border-[var(--border)] bg-[var(--bg)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                  }`}
                >
                  {opt.label}
                </button>
              );
            })}
          </div>

          <div className="flex flex-wrap items-center gap-3 text-xs">
            {graph && (
              <div className="flex flex-wrap items-center gap-3 tabular-nums text-[var(--text-secondary)]">
                <span>
                  <strong className="text-[var(--text-primary)]">{filtered.nodes.length}</strong> nodos
                </span>
                <span>
                  <strong className="text-[var(--text-primary)]">
                    {graph.summary.international_transfer_edges}
                  </strong>{" "}
                  flujos int.
                </span>
                <span>
                  <strong
                    className={
                      graph.summary.alert_flows_count > 0
                        ? "text-[var(--critical)]"
                        : "text-[var(--ok)]"
                    }
                  >
                    {graph.summary.alert_flows_count}
                  </strong>{" "}
                  en alerta
                </span>
              </div>
            )}
            <button
              type="button"
              onClick={handleDownloadSvg}
              disabled={filtered.nodes.length === 0}
              className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--surface)] disabled:opacity-50"
            >
              <DownloadSimple size={14} aria-hidden="true" />
              Descargar SVG
            </button>
          </div>
        </div>

        <div className="overflow-x-auto p-4">
          {filtered.nodes.length === 0 ? (
            <div className="py-12 text-center text-xs text-[var(--text-secondary)]">
              No hay flujos de datos que coincidan con el filtro seleccionado.
            </div>
          ) : (
            <svg
              viewBox={`0 0 ${layout.width} ${layout.height}`}
              className="h-auto w-full min-w-[900px] select-none"
              role="img"
              aria-label="Mapa visual de flujo de datos en 4 columnas"
              onClick={() => setSelectedNodeId(null)}
            >
              <rect
                width={layout.width}
                height={layout.height}
                fill="var(--bg)"
                rx={6}
              />

              {layout.columnHeaders.map((col) => (
                <text
                  key={col.column}
                  x={col.x}
                  y={32}
                  fontSize={11}
                  fontWeight={600}
                  fill="var(--text-secondary)"
                >
                  {col.label.toUpperCase()}
                </text>
              ))}

              {filtered.edges.map((edge) => {
                const src = layout.positions[edge.source];
                const dst = layout.positions[edge.target];
                if (!src || !dst) {
                  return null;
                }
                const highlighted = !blast || blast.connectedEdgeIds.has(edge.id);
                const stroke = getRiskStrokeColor(edge.risk_level, darkMode);
                return (
                  <path
                    key={edge.id}
                    d={buildBezierPath(src, dst)}
                    fill="none"
                    stroke={stroke}
                    strokeWidth={edge.risk_level === "critical" ? 2.4 : 1.7}
                    strokeDasharray={edge.is_international_transfer ? "5 4" : undefined}
                    opacity={highlighted ? 0.92 : 0.16}
                    className="transition-opacity duration-150"
                  />
                );
              })}

              {Object.values(layout.positions).map(({ node, x, y, w, h }) => {
                const isSelected = selectedNode?.id === node.id;
                const isConnected = !blast || blast.connectedNodeIds.has(node.id);
                const borderColor =
                  isSelected || node.risk_level === "critical" || node.risk_level === "high"
                    ? getRiskStrokeColor(node.risk_level, darkMode)
                    : "var(--border)";

                return (
                  <g
                    key={node.id}
                    role="button"
                    tabIndex={0}
                    aria-label={`${node.id} ${node.label}`}
                    opacity={isConnected ? 1 : 0.2}
                    className="lineage-node cursor-pointer outline-none focus:outline-none"
                    onClick={(e) => {
                      e.stopPropagation();
                      setSelectedNodeId((prev) => (prev === node.id ? null : node.id));
                    }}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        setSelectedNodeId((prev) => (prev === node.id ? null : node.id));
                      }
                    }}
                  >
                    <rect
                      x={x}
                      y={y}
                      width={w}
                      height={h}
                      rx={6}
                      ry={6}
                      fill="var(--surface)"
                      stroke={borderColor}
                      strokeWidth={isSelected ? 1.6 : 1.2}
                    />
                    {isSelected && (
                      <rect
                        x={x + 1}
                        y={y + 1}
                        width={w - 2}
                        height={h - 2}
                        rx={5}
                        ry={5}
                        fill="none"
                        stroke={borderColor}
                        strokeWidth={1.6}
                        strokeLinejoin="round"
                        pointerEvents="none"
                      />
                    )}
                    <text
                      x={x + 10}
                      y={y + 23}
                      fontSize={11.5}
                      fontWeight={600}
                      fill="var(--text-primary)"
                    >
                      {truncate(node.label, 27)}
                    </text>
                    <text
                      x={x + 10}
                      y={y + 40}
                      fontSize={9.5}
                      fill="var(--text-secondary)"
                    >
                      {truncate(node.subtitle, 33)}
                    </text>
                    {node.alerts.length > 0 ? (
                      <text
                        x={x + 10}
                        y={y + 56}
                        fontSize={9}
                        fontWeight={600}
                        fill={getRiskStrokeColor(node.risk_level, darkMode)}
                      >
                        {node.alerts.length} alerta(s)
                      </text>
                    ) : (
                      <text x={x + 10} y={y + 56} fontSize={9} fill="var(--text-secondary)">
                        Sin alertas
                      </text>
                    )}
                  </g>
                );
              })}
            </svg>
          )}
        </div>
      </section>

      {selectedNode && blast && (
        <section className="rounded border border-[var(--border)] bg-[var(--surface)] p-4 text-xs">
          <div className="flex flex-wrap items-start justify-between gap-2 border-b border-[var(--border)] pb-3">
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-mono font-bold text-[var(--text-primary)]">
                  {selectedNode.id}
                </span>
                <span className="font-semibold text-[var(--text-primary)]">
                  {selectedNode.label}
                </span>
                <StatusBadge tone={RISK_BADGE_MAP[selectedNode.risk_level].tone}>
                  Riesgo {RISK_BADGE_MAP[selectedNode.risk_level].label}
                </StatusBadge>
              </div>
              <p className="mt-0.5 text-[var(--text-secondary)]">
                Radio de impacto (Blast Radius) — {blast.affectedRats.length} RAT ·{" "}
                {blast.affectedVendors.length} proveedor(es) · {blast.affectedCountries.length}{" "}
                jurisdicción(es)
              </p>
            </div>
            <div className="flex items-center gap-2">
              {selectedNode.node_type === "rat" && (
                <button
                  type="button"
                  onClick={() => onInspectRat(selectedNode.id)}
                  className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-2.5 py-1 font-medium text-[var(--surface)]"
                >
                  Auditar RAT
                </button>
              )}
              {selectedNode.node_type === "vendor" && (
                <button
                  type="button"
                  onClick={() => onInspectVendor(selectedNode.id)}
                  className="cursor-pointer rounded border border-[var(--text-primary)] bg-[var(--text-primary)] px-2.5 py-1 font-medium text-[var(--surface)]"
                >
                  Ver proveedor
                </button>
              )}
              <button
                type="button"
                onClick={() => setSelectedNodeId(null)}
                className="inline-flex cursor-pointer items-center gap-1 rounded border border-[var(--border)] px-2 py-1 text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              >
                <X size={13} aria-hidden="true" />
                Limpiar selección
              </button>
            </div>
          </div>

          <div className="mt-3 grid grid-cols-1 gap-4 md:grid-cols-2">
            <div className="space-y-1.5">
              <h4 className="font-semibold text-[var(--text-primary)]">
                Tratamientos RAT afectados ({blast.affectedRats.length})
              </h4>
              {blast.affectedRats.length === 0 ? (
                <p className="text-[var(--text-secondary)]">Ningún tratamiento conectado.</p>
              ) : (
                <ul className="space-y-1">
                  {blast.affectedRats.map((rat) => (
                    <li key={rat.id} className="flex items-center justify-between gap-2">
                      <span className="truncate text-[var(--text-primary)]">
                        <span className="font-mono font-medium">{rat.id}</span> · {rat.label}
                      </span>
                      <button
                        type="button"
                        onClick={() => onInspectRat(rat.id)}
                        className="shrink-0 cursor-pointer text-[11px] font-medium text-[var(--accent)] hover:underline"
                      >
                        Auditar
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="space-y-1.5">
              <h4 className="inline-flex items-center gap-1 font-semibold text-[var(--text-primary)]">
                <Warning size={14} aria-hidden="true" />
                Alertas abiertas en la cadena ({blast.aggregatedAlerts.length})
              </h4>
              {blast.aggregatedAlerts.length === 0 ? (
                <p className="text-[var(--ok)]">Sin alertas abiertas en la cadena seleccionada.</p>
              ) : (
                <ul className="list-disc space-y-0.5 pl-4 text-[11px] text-[var(--text-primary)]">
                  {blast.aggregatedAlerts.map((alert, idx) => (
                    <li key={idx}>{alert}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </section>
      )}
    </div>
  );
}
