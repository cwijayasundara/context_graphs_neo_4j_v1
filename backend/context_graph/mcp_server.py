"""MCP server exposing the Context-Graph API to any MCP client.

Run via: lennygraph-mcp  (or `python -m backend.context_graph.mcp_server`).
Wire it into Claude Desktop / Cursor / any MCP-aware agent by pointing at this script.
"""

from __future__ import annotations

import asyncio
from typing import Any

from mcp.server.fastmcp import FastMCP

from backend.context_graph.api import ContextGraph


mcp = FastMCP("lennygraph-context-graph")
_graph = ContextGraph()


@mcp.tool()
def semantic_search(query: str, k: int = 10) -> list[dict[str, Any]]:
    """Vector search over podcast chunks."""
    return _graph.semantic_search(query, k=k)


@mcp.tool()
def neighbors(id: str, depth: int = 1, rel_types: list[str] | None = None) -> dict[str, Any]:
    """N-hop subgraph around a node."""
    return _graph.neighbors(id, depth=depth, rel_types=rel_types)


@mcp.tool()
def shortest_path(a: str, b: str, max_depth: int = 4) -> dict[str, Any]:
    """Shortest path between two nodes."""
    return _graph.shortest_path(a, b, max_depth=max_depth)


@mcp.tool()
def episodes_about(entity_id: str, limit: int = 5) -> list[dict[str, Any]]:
    """Episodes that reference a given entity."""
    return _graph.episodes_about(entity_id, limit=limit)


@mcp.tool()
def evidence_for(claim: str, k: int = 6) -> list[dict[str, Any]]:
    """Top supporting chunks for a claim."""
    return _graph.evidence_for(claim, k=k)


@mcp.tool()
def cypher_read_only(query: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Read-only Cypher escape hatch."""
    return _graph.cypher_read_only(query, params=params)


def main() -> None:
    asyncio.run(mcp.run_stdio_async())


if __name__ == "__main__":
    main()
