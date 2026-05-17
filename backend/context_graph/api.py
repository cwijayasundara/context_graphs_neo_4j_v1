"""Context-Graph API — the agent-facing layer over Neo4j.

Every method returns plain JSON-serializable Python (dicts/lists). The same
methods back both the @tool wrappers (consumed by deepagents PTC) and the MCP
server, so any agent can use this graph.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from backend.context_graph import queries as Q
from backend.llm import build_embedder
from backend.neo4j_client import session


_REL_FILTER_DEFAULT = ">"  # any direction


def _rel_filter(rel_types: list[str] | None) -> str:
    if not rel_types:
        return _REL_FILTER_DEFAULT
    return "|".join(rel_types)


@dataclass
class ContextGraph:
    """Thin facade over Neo4j + embeddings.

    Stateless; safe to instantiate per-request or share as a singleton.
    """

    def _embed(self, text: str) -> list[float]:
        return build_embedder().embed_query(text)

    # ------------- retrieval primitives -------------

    def semantic_search(
        self,
        query: str,
        node_labels: list[str] | None = None,
        k: int = 10,
    ) -> list[dict[str, Any]]:
        embedding = self._embed(query)
        with session() as s:
            result = s.run(Q.SEMANTIC_SEARCH_CHUNKS, {"embedding": embedding, "k": k})
            return [r.data() for r in result]

    def keyword_search(
        self,
        query: str,
        node_labels: list[str] | None = None,
        k: int = 10,
    ) -> list[dict[str, Any]]:
        with session() as s:
            result = s.run(
                Q.KEYWORD_SEARCH_NODES,
                {"query": query, "labels": node_labels, "k": k},
            )
            return [r.data() for r in result]

    def hybrid_search(
        self,
        query: str,
        alpha: float = 0.5,
        k: int = 10,
    ) -> list[dict[str, Any]]:
        # Simple RRF blend of semantic + keyword. Will refine after baseline tests.
        sem = self.semantic_search(query, k=k * 2)
        kw = self.keyword_search(query, k=k * 2)
        scored: dict[str, dict[str, Any]] = {}
        for rank, hit in enumerate(sem):
            scored.setdefault(hit["chunk_id"], hit)["_sem_rank"] = rank
        for rank, hit in enumerate(kw):
            entry = scored.setdefault(hit.get("id", f"kw-{rank}"), hit)
            entry["_kw_rank"] = rank
        for hit in scored.values():
            sem_rrf = 1.0 / (60 + hit.get("_sem_rank", k * 4)) if "_sem_rank" in hit else 0.0
            kw_rrf = 1.0 / (60 + hit.get("_kw_rank", k * 4)) if "_kw_rank" in hit else 0.0
            hit["score"] = alpha * sem_rrf + (1 - alpha) * kw_rrf
        return sorted(scored.values(), key=lambda h: h["score"], reverse=True)[:k]

    # ------------- graph primitives -------------

    def get_node(self, id: str) -> dict[str, Any] | None:
        with session() as s:
            row = s.run(Q.GET_NODE, {"id": id}).single()
            return row["node"] if row else None

    def neighbors(
        self,
        id: str,
        depth: int = 1,
        rel_types: list[str] | None = None,
    ) -> dict[str, Any]:
        with session() as s:
            row = s.run(
                Q.NEIGHBORS,
                {"id": id, "depth": depth, "rel_filter": _rel_filter(rel_types)},
            ).single()
            return row.data() if row else {"nodes": [], "edges": []}

    def shortest_path(self, a: str, b: str, max_depth: int = 4) -> dict[str, Any]:
        with session() as s:
            row = s.run(
                Q.SHORTEST_PATH, {"a": a, "b": b, "max_depth": max_depth}
            ).single()
            return row.data() if row else {"nodes": [], "edges": []}

    # ------------- composed / convenience -------------

    def episodes_about(self, entity_id: str, limit: int = 5) -> list[dict[str, Any]]:
        with session() as s:
            return [
                r.data()
                for r in s.run(Q.EPISODES_ABOUT, {"id": entity_id, "limit": limit})
            ]

    def co_mentioned(self, a: str, b: str) -> list[dict[str, Any]]:
        with session() as s:
            return [r.data() for r in s.run(Q.CO_MENTIONED, {"a": a, "b": b})]

    def evidence_for(self, claim: str, k: int = 6) -> list[dict[str, Any]]:
        embedding = self._embed(claim)
        with session() as s:
            return [
                r.data()
                for r in s.run(Q.EVIDENCE_FOR, {"embedding": embedding, "k": k})
            ]

    # ------------- escape hatch -------------

    def cypher_read_only(self, query: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """Read-only Cypher. Rejects statements that look like writes."""
        forbidden = ("CREATE", "MERGE", "DELETE", "SET", "REMOVE", "DROP", "CALL { ", "LOAD ")
        upper = query.upper()
        if any(token in upper for token in forbidden):
            raise ValueError("cypher_read_only forbids write keywords.")
        with session() as s:
            return [r.data() for r in s.run(query, params or {})]
