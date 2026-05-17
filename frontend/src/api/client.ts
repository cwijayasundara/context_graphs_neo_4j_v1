export type Citation = {
  chunk_id: string;
  text: string;
  episode_id: string;
  episode_title: string;
  episode_url?: string;
  score?: number;
};

export type GraphNode = { id: string; _labels: string[]; name?: string; [k: string]: unknown };
export type GraphEdge = {
  id: string;
  type: string;
  start: string;
  end: string;
  props?: Record<string, unknown>;
};
export type SubGraph = { nodes: GraphNode[]; edges: GraphEdge[] };

export async function fetchNeighbors(nodeId: string, depth = 1): Promise<SubGraph> {
  const res = await fetch(`/graph/neighbors/${encodeURIComponent(nodeId)}?depth=${depth}`);
  if (!res.ok) throw new Error(`neighbors failed: ${res.status}`);
  return res.json();
}

export async function searchGraph(query: string, k = 10): Promise<Citation[]> {
  const res = await fetch("/graph/search", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, k }),
  });
  if (!res.ok) throw new Error(`search failed: ${res.status}`);
  return res.json();
}
