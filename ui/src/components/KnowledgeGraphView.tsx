import React, { useMemo, useRef, useState } from "react";
import type { DashboardState, GraphNode, StrandSummary } from "../types";

interface KnowledgeGraphViewProps {
  state: DashboardState;
  initialStrandFilter: string | null;
  initialSelectedSlug?: string | null;
  canMessage: boolean;
  onSendMessage: (text: string) => void;
}

const NODE_W = 196;
const NODE_H = 62;
const COL_GAP = 42;
const ROW_GAP = 34;
const PAD_X = 28;
const PAD_Y = 54;

function statusColor(status: GraphNode["status"]): string {
  switch (status) {
    case "mastered":
      return "var(--color-text-success, #22c55e)";
    case "shaky":
      return "var(--color-text-warning, #f59e0b)";
    case "misconception":
      return "var(--color-text-danger, #ef4444)";
    case "gap":
      return "var(--color-text-info, #60a5fa)";
    default:
      return "var(--color-text-secondary, #94a3b8)";
  }
}

function shortLabel(slug: string): string {
  const clean = slug.replace(/^p-/, "").replace(/-/g, " ");
  return clean.length > 26 ? clean.slice(0, 25) + "..." : clean;
}

export const KnowledgeGraphView: React.FC<KnowledgeGraphViewProps> = ({
  state,
  initialStrandFilter,
  initialSelectedSlug,
  canMessage,
  onSendMessage,
}) => {
  const [strandFilter, setStrandFilter] = useState<string>(initialStrandFilter || "all");
  const [selectedSlug, setSelectedSlug] = useState<string | null>(initialSelectedSlug || null);
  const [zoom, setZoom] = useState<number>(1);
  const [pan, setPan] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
  const dragRef = useRef<{ active: boolean; x: number; y: number; px: number; py: number }>({
    active: false,
    x: 0,
    y: 0,
    px: 0,
    py: 0,
  });

  const strands = state.strands || [];
  const allNodes = state.nodes || [];
  const allEdges = state.edges || [];

  const filteredStrands: StrandSummary[] = useMemo(
    () => (strandFilter === "all" ? strands : strands.filter((s) => s.slug === strandFilter)),
    [strands, strandFilter]
  );

  const layout = useMemo(() => {
    const visibleStrandSet = new Set(filteredStrands.map((s) => s.slug));
    const visibleNodes = allNodes.filter(
      (n) => strandFilter === "all" || visibleStrandSet.has(n.strand)
    );
    const nodeMap = new Map(visibleNodes.map((n) => [n.slug, n]));

    // Compute topological depth for each node via follows edges
    const depthCache = new Map<string, number>();
    const visiting = new Set<string>();
    const getDepth = (slug: string): number => {
      if (depthCache.has(slug)) return depthCache.get(slug)!;
      if (visiting.has(slug)) return 0;
      visiting.add(slug);
      const n = nodeMap.get(slug);
      let d = 0;
      if (n) {
        for (const prem of n.follows) {
          if (nodeMap.has(prem)) {
            d = Math.max(d, getDepth(prem) + 1);
          }
        }
      }
      visiting.delete(slug);
      depthCache.set(slug, d);
      return d;
    };
    visibleNodes.forEach((n) => getDepth(n.slug));

    const positions = new Map<string, { x: number; y: number }>();
    const colHeaders: { slug: string; title: string; mastery_pct: number; x: number; width: number }[] = [];

    let curX = PAD_X;
    let maxY = 260;

    for (const s of filteredStrands) {
      const sNodes = visibleNodes
        .filter((n) => n.strand === s.slug)
        .sort((a, b) => {
          const da = depthCache.get(a.slug) ?? 0;
          const db = depthCache.get(b.slug) ?? 0;
          if (da !== db) return da - db;
          return a.slug.localeCompare(b.slug);
        });

      colHeaders.push({
        slug: s.slug,
        title: s.title,
        mastery_pct: s.mastery_pct,
        x: curX,
        width: NODE_W,
      });

      sNodes.forEach((n, idx) => {
        const y = PAD_Y + idx * (NODE_H + ROW_GAP);
        positions.set(n.slug, { x: curX, y });
        maxY = Math.max(maxY, y + NODE_H + 40);
      });

      curX += NODE_W + COL_GAP;
    }

    const visibleEdges = allEdges.filter(
      (e) => positions.has(e.source) && positions.has(e.target)
    );

    return {
      width: Math.max(curX + PAD_X, 520),
      height: maxY,
      nodes: visibleNodes,
      edges: visibleEdges,
      positions,
      colHeaders,
    };
  }, [filteredStrands, allNodes, allEdges, strandFilter]);

  const selectedNode: GraphNode | null = useMemo(() => {
    if (!selectedSlug) return null;
    return allNodes.find((n) => n.slug === selectedSlug) || null;
  }, [selectedSlug, allNodes]);

  const handleMouseDown = (e: React.MouseEvent) => {
    dragRef.current = {
      active: true,
      x: e.clientX,
      y: e.clientY,
      px: pan.x,
      py: pan.y,
    };
  };

  const handleMouseMove = (e: React.MouseEvent) => {
    if (!dragRef.current.active) return;
    setPan({
      x: dragRef.current.px + (e.clientX - dragRef.current.x),
      y: dragRef.current.py + (e.clientY - dragRef.current.y),
    });
  };

  const handleMouseUp = () => {
    dragRef.current.active = false;
  };

  const handleWheel = (e: React.WheelEvent) => {
    e.preventDefault();
    const factor = e.deltaY < 0 ? 1.1 : 0.9;
    setZoom((z) => Math.max(0.45, Math.min(2.0, Number((z * factor).toFixed(2)))));
  };

  return (
    <div className="graph-layout">
      <div className="graph-toolbar">
        <div className="filter-pills">
          <button
            className={`btn btn-sm ${strandFilter === "all" ? "btn-primary" : ""}`}
            onClick={() => {
              setStrandFilter("all");
              setPan({ x: 0, y: 0 });
            }}
          >
            All Strands ({allNodes.length})
          </button>
          {strands.map((s) => (
            <button
              key={s.slug}
              className={`btn btn-sm ${strandFilter === s.slug ? "btn-primary" : ""}`}
              onClick={() => {
                setStrandFilter(s.slug);
                setPan({ x: 0, y: 0 });
              }}
            >
              {s.slug} ({s.mastery_pct}%)
            </button>
          ))}
        </div>
        <div style={{ display: "flex", gap: 5 }}>
          <button className="btn btn-sm" onClick={() => setZoom((z) => Math.max(0.45, Number((z - 0.15).toFixed(2))))}>
            -
          </button>
          <button className="btn btn-sm" onClick={() => { setZoom(1); setPan({ x: 0, y: 0 }); }}>
            {Math.round(zoom * 100)}%
          </button>
          <button className="btn btn-sm" onClick={() => setZoom((z) => Math.min(2.0, Number((z + 0.15).toFixed(2))))}>
            +
          </button>
        </div>
      </div>

      <div className="graph-legend">
        <span className="legend-item">
          <span className="legend-dot seg-mastered" /> Mastered (&gt;=80%)
        </span>
        <span className="legend-item">
          <span className="legend-dot seg-shaky" /> Shaky / Accepted
        </span>
        <span className="legend-item">
          <span className="legend-dot seg-misconception" /> Misconception
        </span>
        <span className="legend-item">
          <span className="legend-dot seg-gap" /> Probed Gap
        </span>
        <span className="legend-item muted">Drag to pan, scroll to zoom, click any node to inspect</span>
      </div>

      <div
        className="graph-canvas-wrap"
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseUp}
        onWheel={handleWheel}
      >
        <svg width="100%" height="100%">
          <defs>
            <marker
              id="arrow-follows"
              viewBox="0 0 10 10"
              refX="9"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--color-text-secondary, #94a3b8)" />
            </marker>
            <marker
              id="arrow-active"
              viewBox="0 0 10 10"
              refX="9"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--color-text-info, #3b82f6)" />
            </marker>
          </defs>

          <g transform={`translate(${pan.x}, ${pan.y}) scale(${zoom})`}>
            {/* Strand column headers */}
            {layout.colHeaders.map((col) => (
              <g key={col.slug} transform={`translate(${col.x}, 14)`}>
                <text
                  x={0}
                  y={14}
                  fontSize="12"
                  fontWeight="700"
                  fill="var(--color-text-primary, #e6e8ef)"
                >
                  {col.title.length > 22 ? col.title.slice(0, 21) + "..." : col.title}
                </text>
                <text
                  x={col.width}
                  y={14}
                  textAnchor="end"
                  fontSize="11.5"
                  fontWeight="600"
                  fill="var(--color-text-secondary, #9aa4b2)"
                >
                  {col.mastery_pct}%
                </text>
                <line
                  x1={0}
                  y1={24}
                  x2={col.width}
                  y2={24}
                  stroke="var(--color-border-primary, rgba(148,163,184,0.25))"
                  strokeWidth="1"
                />
              </g>
            ))}

            {/* Directed prerequisite edges */}
            {layout.edges.map((edge, idx) => {
              const src = layout.positions.get(edge.source)!;
              const tgt = layout.positions.get(edge.target)!;
              const isRelated =
                selectedSlug === edge.source || selectedSlug === edge.target;
              const sameCol = Math.abs(src.x - tgt.x) < 10;

              let pathD: string;
              if (sameCol) {
                const x1 = src.x + NODE_W / 2;
                const y1 = src.y + NODE_H;
                const x2 = tgt.x + NODE_W / 2;
                const y2 = tgt.y;
                const midY = (y1 + y2) / 2;
                pathD = `M ${x1} ${y1} C ${x1} ${midY}, ${x2} ${midY}, ${x2} ${y2}`;
              } else {
                const goRight = tgt.x > src.x;
                const x1 = goRight ? src.x + NODE_W : src.x;
                const y1 = src.y + NODE_H / 2;
                const x2 = goRight ? tgt.x : tgt.x + NODE_W;
                const y2 = tgt.y + NODE_H / 2;
                const dx = Math.abs(x2 - x1) * 0.45;
                pathD = `M ${x1} ${y1} C ${goRight ? x1 + dx : x1 - dx} ${y1}, ${
                  goRight ? x2 - dx : x2 + dx
                } ${y2}, ${x2} ${y2}`;
              }

              return (
                <path
                  key={`${edge.source}-${edge.target}-${idx}`}
                  d={pathD}
                  fill="none"
                  stroke={
                    isRelated
                      ? "var(--color-text-info, #3b82f6)"
                      : "var(--color-text-secondary, #94a3b8)"
                  }
                  strokeOpacity={isRelated ? 0.95 : 0.45}
                  strokeWidth={isRelated ? 2 : 1.3}
                  strokeDasharray={edge.kind === "supports" ? "4 3" : undefined}
                  markerEnd={isRelated ? "url(#arrow-active)" : "url(#arrow-follows)"}
                />
              );
            })}

            {/* Proposition Nodes */}
            {layout.nodes.map((node) => {
              const pos = layout.positions.get(node.slug);
              if (!pos) return null;
              const isSelected = selectedSlug === node.slug;
              const color = statusColor(node.status);
              return (
                <g
                  key={node.slug}
                  transform={`translate(${pos.x}, ${pos.y})`}
                  style={{ cursor: "pointer" }}
                  onClick={(e) => {
                    e.stopPropagation();
                    setSelectedSlug(node.slug);
                  }}
                >
                  <rect
                    width={NODE_W}
                    height={NODE_H}
                    rx={8}
                    fill="var(--color-background-primary, #0f1117)"
                    stroke={isSelected ? "var(--color-text-info, #3b82f6)" : color}
                    strokeWidth={isSelected ? 2.4 : 1.5}
                  />
                  {/* Left status accent bar */}
                  <rect width={5} height={NODE_H} rx={2} fill={color} />
                  <text
                    x={14}
                    y={23}
                    fontSize="12"
                    fontWeight="600"
                    fill="var(--color-text-primary, #e6e8ef)"
                  >
                    {shortLabel(node.slug)}
                  </text>
                  <text
                    x={14}
                    y={44}
                    fontSize="11"
                    fill="var(--color-text-secondary, #9aa4b2)"
                  >
                    {node.status}
                    {node.needs_refresh ? " · retest" : ""}
                  </text>
                  <text
                    x={NODE_W - 12}
                    y={44}
                    textAnchor="end"
                    fontSize="12.5"
                    fontWeight="700"
                    fill={color}
                  >
                    {node.effective_score}%
                  </text>
                  {/* Mini progress bar along bottom */}
                  <rect
                    x={12}
                    y={NODE_H - 9}
                    width={NODE_W - 24}
                    height={3.5}
                    rx={2}
                    fill="var(--color-background-tertiary, rgba(148,163,184,0.18))"
                  />
                  <rect
                    x={12}
                    y={NODE_H - 9}
                    width={((NODE_W - 24) * node.effective_score) / 100}
                    height={3.5}
                    rx={2}
                    fill={color}
                  />
                </g>
              );
            })}
          </g>
        </svg>
      </div>

      {selectedNode && (
        <div className="inspector">
          <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", gap: 8 }}>
            <div>
              <div className="mono" style={{ fontWeight: 700, fontSize: 13.5 }}>
                {selectedNode.slug}
              </div>
              <div className="muted" style={{ fontSize: 12 }}>
                Strand: <span className="mono">{selectedNode.strand}</span> · Level:{" "}
                <strong>{selectedNode.level}</strong>
              </div>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
              <span
                className={`pill ${
                  selectedNode.status === "mastered"
                    ? "success"
                    : selectedNode.status === "misconception"
                    ? "danger"
                    : selectedNode.status === "shaky"
                    ? "warning"
                    : ""
                }`}
              >
                {selectedNode.effective_score}% ({selectedNode.status})
              </span>
              {selectedNode.freshness_pct !== null && (
                <span className="pill">Freshness {selectedNode.freshness_pct}%</span>
              )}
              <button className="btn btn-sm" onClick={() => setSelectedSlug(null)}>
                Close
              </button>
            </div>
          </div>

          <div>{selectedNode.statement}</div>

          {selectedNode.source && (
            <div className="muted" style={{ fontSize: 12 }}>
              <strong>Source:</strong> {selectedNode.source}
            </div>
          )}

          {selectedNode.has_open_misconception && (
            <div className="banner danger" style={{ marginBottom: 0 }}>
              <div>
                <strong>Open misconception:</strong> {selectedNode.misconception_note}
              </div>
            </div>
          )}

          {(selectedNode.follows.length > 0 || selectedNode.supports.length > 0) && (
            <div style={{ display: "flex", flexWrap: "wrap", gap: 6, alignItems: "center" }}>
              {selectedNode.follows.length > 0 && (
                <>
                  <span className="muted" style={{ fontSize: 11.5 }}>Prerequisites:</span>
                  {selectedNode.follows.map((p) => (
                    <button key={p} className="btn btn-sm mono" onClick={() => setSelectedSlug(p)}>
                      {p}
                    </button>
                  ))}
                </>
              )}
              {selectedNode.supports.length > 0 && (
                <>
                  <span className="muted" style={{ fontSize: 11.5 }}>Supports:</span>
                  {selectedNode.supports.map((p) => (
                    <button key={p} className="btn btn-sm mono" onClick={() => setSelectedSlug(p)}>
                      {p}
                    </button>
                  ))}
                </>
              )}
            </div>
          )}

          {canMessage && (
            <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
              <button
                className="btn btn-primary btn-sm"
                onClick={() => onSendMessage(`practice ${selectedNode.slug}`)}
              >
                Practice This Node
              </button>
              <button
                className="btn btn-sm"
                onClick={() => onSendMessage(`learn ${selectedNode.strand}`)}
              >
                Learn Strand ({selectedNode.strand})
              </button>
            </div>
          )}

          <div>
            <div style={{ fontWeight: 600, fontSize: 12, marginBottom: 6 }}>
              Attempt History ({selectedNode.history.length})
            </div>
            {selectedNode.history.length === 0 ? (
              <div className="muted" style={{ fontSize: 12 }}>
                No graded attempts logged yet.
              </div>
            ) : (
              <div className="history-list">
                {[...selectedNode.history].reverse().map((h, i) => (
                  <div key={i} className="history-row">
                    <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                      <span>
                        <strong>{h.kind}</strong> · {h.verdict || "observation"}
                        {h.confidence !== null ? ` · ${h.confidence}% conf` : ""}
                        {h.miss ? ` · miss: ${h.miss}` : ""}
                      </span>
                      <span className="muted">{h.date}</span>
                    </div>
                    {h.note && <div className="muted" style={{ marginTop: 2 }}>{h.note}</div>}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
