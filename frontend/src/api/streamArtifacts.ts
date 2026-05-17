import type { AgentEvent } from "./sse";
import type { Citation, GraphEdge, GraphNode, SubGraph } from "./client";

export type StreamArtifacts = {
  citations: Citation[];
  subgraph: SubGraph | null;
};

export function deriveStreamArtifacts(events: AgentEvent[]): StreamArtifacts {
  const citations: Citation[] = [];
  const nodes = new Map<string, GraphNode>();
  const edges = new Map<string, GraphEdge>();

  for (const ev of events) {
    for (const result of extractResults(ev)) {
      collectResult(result, citations, nodes, edges);
    }
  }

  return {
    citations,
    subgraph: nodes.size
      ? { nodes: Array.from(nodes.values()), edges: Array.from(edges.values()) }
      : null,
  };
}

function collectResult(
  result: unknown,
  citations: Citation[],
  nodes: Map<string, GraphNode>,
  edges: Map<string, GraphEdge>,
): void {
  if (Array.isArray(result)) {
    for (const row of result) collectResult(row, citations, nodes, edges);
    return;
  }
  if (!isRecord(result)) return;

  if (Array.isArray(result.nodes)) {
    for (const node of result.nodes) addGraphNode(node, nodes);
  }
  if (Array.isArray(result.edges)) {
    for (const edge of result.edges) addGraphEdge(edge, edges);
  }

  if (typeof result.chunk_id === "string" && typeof result.episode_id === "string") {
    const citation = result as Citation;
    citations.push(citation);
    addGraphNode(
      {
        id: citation.episode_id,
        _labels: ["Episode"],
        name: citation.episode_title || citation.episode_id,
      },
      nodes,
    );
    addGraphNode(
      {
        id: citation.chunk_id,
        _labels: ["Chunk"],
        name: chunkCaption(citation.chunk_id),
      },
      nodes,
    );
    addGraphEdge(
      {
        id: `${citation.episode_id}->${citation.chunk_id}`,
        type: "HAS_CHUNK",
        start: citation.episode_id,
        end: citation.chunk_id,
      },
      edges,
    );
    return;
  }

  if (typeof result.id === "string" && Array.isArray(result.labels)) {
    addGraphNode(
      {
        id: result.id,
        _labels: result.labels.filter((label): label is string => typeof label === "string"),
        name: typeof result.name === "string" ? result.name : result.id,
      },
      nodes,
    );
  }
}

function extractResults(ev: AgentEvent): unknown[] {
  const data = isRecord(ev.data) ? (ev.data.data ?? ev.data) : ev.data;
  const results: unknown[] = [];

  if (isRecord(data)) {
    results.push(readToolLikeOutput(data.output));
    results.push(readToolLikeOutput(data.result));
    if (isRecord(data.chunk) && Array.isArray(data.chunk.messages)) {
      for (const message of data.chunk.messages) {
        results.push(readToolLikeOutput(message));
      }
    }
  }

  return results.filter((result) => result !== undefined);
}

function readToolLikeOutput(value: unknown): unknown {
  if (!value) return undefined;
  if (isRecord(value) && "content" in value && !Array.isArray(value)) {
    return safeJSON(value.content);
  }
  return value;
}

function safeJSON(value: unknown): unknown {
  if (typeof value !== "string") return value;
  try {
    return JSON.parse(value);
  } catch {
    return value;
  }
}

function addGraphNode(value: unknown, nodes: Map<string, GraphNode>): void {
  if (!isRecord(value) || typeof value.id !== "string") return;
  const labels = Array.isArray(value._labels)
    ? value._labels
    : Array.isArray(value.labels)
      ? value.labels
      : ["Node"];
  nodes.set(value.id, {
    ...(value as Record<string, unknown>),
    id: value.id,
    _labels: labels.filter((label): label is string => typeof label === "string"),
    name: typeof value.name === "string" ? value.name : String(value.name ?? value.id),
  });
}

function addGraphEdge(value: unknown, edges: Map<string, GraphEdge>): void {
  if (
    !isRecord(value) ||
    typeof value.id !== "string" ||
    typeof value.type !== "string" ||
    typeof value.start !== "string" ||
    typeof value.end !== "string"
  ) {
    return;
  }
  edges.set(value.id, value as GraphEdge);
}

function chunkCaption(chunkId: string): string {
  const chunk = chunkId.match(/chunk::(\d+)$/);
  return chunk ? `Chunk ${chunk[1]}` : chunkId;
}

function isRecord(value: unknown): value is Record<string, any> {
  return Boolean(value && typeof value === "object");
}
