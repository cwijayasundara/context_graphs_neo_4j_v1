"""@tool wrappers around ContextGraph for deepagents PTC + LangChain agents."""

from __future__ import annotations

from typing import Any

from langchain_core.tools import tool

from backend.context_graph.api import ContextGraph


_cg: ContextGraph | None = None


def _graph() -> ContextGraph:
    global _cg
    if _cg is None:
        _cg = ContextGraph()
    return _cg


@tool
def semantic_search(query: str, node_labels: list[str] | None = None, k: int = 10) -> list[dict[str, Any]]:
    """Vector search over chunks. Returns top-k chunks with episode context."""
    return _graph().semantic_search(query, node_labels=node_labels, k=k)


@tool
def keyword_search(query: str, node_labels: list[str] | None = None, k: int = 10) -> list[dict[str, Any]]:
    """Full-text search over entity names. Returns matching nodes."""
    return _graph().keyword_search(query, node_labels=node_labels, k=k)


@tool
def hybrid_search(query: str, alpha: float = 0.5, k: int = 10) -> list[dict[str, Any]]:
    """RRF-blended vector + keyword search."""
    return _graph().hybrid_search(query, alpha=alpha, k=k)


@tool
def get_node(id: str) -> dict[str, Any] | None:
    """Fetch one node by id, with all properties and labels."""
    return _graph().get_node(id)


@tool
def neighbors(id: str, depth: int = 1, rel_types: list[str] | None = None) -> dict[str, Any]:
    """N-hop neighborhood subgraph (nodes + edges) around a node."""
    return _graph().neighbors(id, depth=depth, rel_types=rel_types)


@tool
def shortest_path(a: str, b: str, max_depth: int = 4) -> dict[str, Any]:
    """Shortest undirected path between two nodes by id."""
    return _graph().shortest_path(a, b, max_depth=max_depth)


@tool
def episodes_about(entity_id: str, limit: int = 5) -> list[dict[str, Any]]:
    """Episodes that mention/discuss a given entity."""
    return _graph().episodes_about(entity_id, limit=limit)


@tool
def co_mentioned(a: str, b: str) -> list[dict[str, Any]]:
    """Episodes that mention both entities."""
    return _graph().co_mentioned(a, b)


@tool
def evidence_for(claim: str, k: int = 6) -> list[dict[str, Any]]:
    """Top chunks supporting a claim, for citation. Use this for every cited statement."""
    return _graph().evidence_for(claim, k=k)


@tool
def cypher_read_only(query: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Escape hatch: read-only Cypher. Write keywords are rejected."""
    return _graph().cypher_read_only(query, params=params)


def all_tools() -> list[Any]:
    return [
        semantic_search,
        keyword_search,
        hybrid_search,
        get_node,
        neighbors,
        shortest_path,
        episodes_about,
        co_mentioned,
        evidence_for,
        cypher_read_only,
    ]
