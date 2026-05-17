import { useEffect, useMemo, useRef, useState } from "react";
import type NVL from "@neo4j-nvl/base";
import { InteractiveNvlWrapper } from "@neo4j-nvl/react";
import type { SubGraph } from "../api/client";

const LABEL_COLORS: Record<string, string> = {
  Episode: "#6aa8ff",
  Person: "#f59e0b",
  Company: "#10b981",
  Product: "#a78bfa",
  Concept: "#ef4444",
  Topic: "#94a3b8",
  Chunk: "#3f3f46",
  Quote: "#fb7185",
};

export function GraphCanvas({
  subgraph,
  className = "",
  expanded = false,
  onToggleExpanded,
}: {
  subgraph: SubGraph | null;
  className?: string;
  expanded?: boolean;
  onToggleExpanded?: () => void;
}) {
  const nvlRef = useRef<NVL | null>(null);
  const graphFrameRef = useRef<HTMLDivElement | null>(null);
  const [selectedLabel, setSelectedLabel] = useState<string | null>(null);
  const { nodes, rels } = useMemo(() => {
    if (!subgraph) return { nodes: [], rels: [] };
    const nodes = subgraph.nodes.map((n) => {
      const label = n._labels?.[0] ?? "Node";
      return {
        id: n.id,
        captions: [{ value: (n.name as string) ?? n.id, styles: ["bold"] }],
        color: LABEL_COLORS[label] ?? "#475569",
        size: label === "Episode" ? 56 : label === "Chunk" ? 34 : 44,
      };
    });
    const rels = subgraph.edges.map((e) => ({
      id: e.id,
      from: e.start,
      to: e.end,
      captions: [{ value: e.type }],
    }));
    return { nodes, rels };
  }, [subgraph]);

  useEffect(() => {
    if (!nodes.length) return;
    const nodeIds = nodes.map((node) => node.id);
    function fitGraph() {
      nvlRef.current?.fit(nodeIds, { minZoom: 0.9, maxZoom: 2.2, animated: false });
    }

    const fitTimer = window.setTimeout(fitGraph, 250);
    const observer = new ResizeObserver(() => {
      window.setTimeout(fitGraph, 80);
    });
    if (graphFrameRef.current) {
      observer.observe(graphFrameRef.current);
    }
    return () => {
      window.clearTimeout(fitTimer);
      observer.disconnect();
    };
  }, [nodes, expanded]);

  if (!subgraph || !nodes.length) {
    return (
      <div className={`pane graph-pane ${className}`.trim()}>
        <div className="graph-toolbar">
          <span>Graph</span>
          {onToggleExpanded && (
            <button
              type="button"
              className="icon-button"
              onClick={onToggleExpanded}
              aria-label={expanded ? "Collapse graph" : "Expand graph"}
              title={expanded ? "Collapse graph" : "Expand graph"}
            >
              {expanded ? "↙" : "⤢"}
            </button>
          )}
        </div>
        <div className="muted" style={{ padding: 16 }}>
          The graph will appear here once an answer is received.
        </div>
      </div>
    );
  }

  return (
    <div className={`pane graph-pane ${className}`.trim()}>
      <div className="graph-toolbar">
        <span>Graph</span>
        {onToggleExpanded && (
          <button
            type="button"
            className="icon-button"
            onClick={onToggleExpanded}
            aria-label={expanded ? "Collapse graph" : "Expand graph"}
            title={expanded ? "Collapse graph" : "Expand graph"}
          >
            {expanded ? "↙" : "⤢"}
          </button>
        )}
      </div>
      <div className="graph-canvas" ref={graphFrameRef}>
        <InteractiveNvlWrapper
          ref={nvlRef}
          nodes={nodes}
          rels={rels}
          mouseEventCallbacks={{
            onNodeClick: (node) => {
              setSelectedLabel(String(node?.captions?.[0]?.value ?? node?.id ?? "Selected node"));
            },
            onRelationshipClick: (relationship) => {
              setSelectedLabel(String(relationship?.captions?.[0]?.value ?? relationship?.id ?? "Selected relationship"));
            },
            onCanvasClick: () => setSelectedLabel(null),
          }}
          interactionOptions={{
            selectOnClick: true,
          }}
          layout="forceDirected"
          layoutOptions={{ gravity: 0.03 }}
          nvlOptions={{
            disableWebWorkers: true,
            initialZoom: 1.4,
            maxZoom: 4,
            minZoom: 0.25,
            disableTelemetry: true,
          }}
        />
      </div>
      {selectedLabel && <div className="graph-selection">{selectedLabel}</div>}
    </div>
  );
}
