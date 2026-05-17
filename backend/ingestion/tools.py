"""Ingestion tools registered for deepagents PTC.

The agent's QuickJS interpreter calls these via `await tools.<name>(...)`
to drive episode processing, alias resolution, and graph upserts.
"""

from __future__ import annotations

from typing import Any

from langchain_core.tools import tool

from backend.ingestion import loader
from backend.ingestion.chunker import chunk_text as _chunk_text
from backend.ingestion.embeddings import embed_texts
from backend.ingestion.extractor import extract_from_chunk
from backend.ingestion.pipeline import ingest_episode
from backend.ingestion.resolver import canonicalize, entity_id
from backend.ingestion.transcripts import (
    fetch_episode_list,
    fetch_transcript,
    list_episode_slugs,
)


def _slug_from_id(episode_id: str) -> str:
    return episode_id.split("::", 1)[1] if "::" in episode_id else episode_id


@tool
def list_episodes_pending(limit: int = 10) -> list[dict[str, Any]]:
    """List episodes that don't yet have an :Episode node in the graph.

    Only fetches frontmatter for the first `limit` pending slugs (cheap, ~`limit`
    HTTP calls), not for the entire 300+ episode catalog.
    """
    from backend.neo4j_client import session

    all_slugs = list_episode_slugs()
    with session() as s:
        existing = {row["id"] for row in s.run("MATCH (e:Episode) RETURN e.id AS id")}
    pending_slugs = [slug for slug in all_slugs if f"lenny::{slug}" not in existing][: max(limit, 0)]
    feed = fetch_episode_list(pending_slugs)
    return [
        {"id": e.id, "title": e.title, "url": e.url, "published_at": e.published_at}
        for e in feed
    ]


@tool
def fetch_transcript_tool(episode_id: str) -> dict[str, Any]:
    """Fetch + cache the transcript for one episode by id."""
    feed = {e.id: e for e in fetch_episode_list([_slug_from_id(episode_id)])}
    if episode_id not in feed:
        raise ValueError(f"Unknown episode id: {episode_id}")
    meta = feed[episode_id]
    text = fetch_transcript(meta)
    return {
        "episode_id": episode_id,
        "title": meta.title,
        "url": meta.url,
        "published_at": meta.published_at,
        "duration_s": meta.duration_s,
        "summary": meta.summary,
        "transcript": text,
        "ok": text is not None,
    }


@tool
def chunk_transcript(episode_id: str, text: str, target_tokens: int = 500) -> list[dict[str, Any]]:
    """Split a transcript into chunks suitable for embedding + extraction."""
    chunks = _chunk_text(text, episode_id=episode_id, target_tokens=target_tokens)
    return [{"id": c.id, "text": c.text, "position": c.position} for c in chunks]


@tool
def extract_entities(chunk_text: str) -> dict[str, Any]:
    """Extract entities, relations, and quotes from a single chunk."""
    result = extract_from_chunk(chunk_text)
    return result.model_dump()


@tool
def resolve_entity(name: str, label: str) -> dict[str, str]:
    """Canonicalize a name via the alias map and return a stable graph id."""
    canonical = canonicalize(name)
    return {"canonical": canonical, "id": entity_id(label, canonical)}


@tool
def upsert_episode(
    id: str,
    title: str,
    published_at: str,
    url: str,
    summary: str | None = None,
    duration_s: int | None = None,
) -> str:
    """MERGE an Episode node. Returns its id."""
    return loader.upsert_episode(
        {
            "id": id,
            "title": title,
            "published_at": published_at,
            "url": url,
            "summary": summary,
            "duration_s": duration_s,
        }
    )


@tool
def upsert_chunks_with_embeddings(episode_id: str, chunks: list[dict[str, Any]]) -> int:
    """Embed chunk texts via text-embedding-3-small and MERGE Chunk nodes."""
    embeddings = embed_texts([c["text"] for c in chunks])
    enriched = [
        {"id": c["id"], "text": c["text"], "position": c["position"], "embedding": emb}
        for c, emb in zip(chunks, embeddings)
    ]
    return loader.upsert_chunks(episode_id, enriched)


@tool
def upsert_nodes(nodes: list[dict[str, Any]]) -> int:
    """MERGE entity nodes. Each item: {label, id, properties}."""
    count = 0
    for n in nodes:
        loader.upsert_node(n["label"], n["id"], n.get("properties", {}))
        count += 1
    return count


@tool
def upsert_edges(edges: list[dict[str, Any]]) -> int:
    """MERGE relationships. Each item: {source_id, type, target_id, props?}."""
    count = 0
    for e in edges:
        loader.upsert_relation(e["source_id"], e["type"], e["target_id"], e.get("props"))
        count += 1
    return count


@tool
def link_episode_mentions(episode_id: str, entity_ids: list[str]) -> int:
    """Increment MENTIONS edges from an episode to a batch of entities."""
    return loader.link_mentions(episode_id, entity_ids)


@tool
def ingest_one_episode(episode_id: str, target_tokens: int = 500) -> dict[str, Any]:
    """End-to-end ingest of one episode: fetch → chunk → embed → extract → upsert.

    Prefer this over driving the full pipeline from the interpreter; the inner
    loop runs in Python with batched embedding calls. Returns counts on success.
    """
    feed = {e.id: e for e in fetch_episode_list([_slug_from_id(episode_id)])}
    if episode_id not in feed:
        raise ValueError(f"Unknown episode id: {episode_id}")
    result = ingest_episode(feed[episode_id], target_tokens=target_tokens)
    return {
        "episode_id": result.episode_id,
        "status": result.status,
        "chunks": result.chunks,
        "entities": result.entities,
        "relations": result.relations,
        "note": result.note,
    }


def all_tools() -> list[Any]:
    return [
        list_episodes_pending,
        ingest_one_episode,
        fetch_transcript_tool,
        chunk_transcript,
        extract_entities,
        resolve_entity,
        upsert_episode,
        upsert_chunks_with_embeddings,
        upsert_nodes,
        upsert_edges,
        link_episode_mentions,
    ]
