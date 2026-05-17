"""End-to-end ingestion of one episode in Python.

Exposed as the `ingest_one_episode` tool so the agent does not need to drive
the entire pipeline from the interpreter. PTC is reserved for fan-out across
episodes and for entity-resolution decisions.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from backend.ingestion import loader
from backend.ingestion.chunker import chunk_text
from backend.ingestion.embeddings import embed_texts
from backend.ingestion.extractor import extract_from_chunk
from backend.ingestion.resolver import canonicalize, entity_id
from backend.ingestion.transcripts import EpisodeMeta, fetch_transcript


log = logging.getLogger(__name__)


@dataclass
class IngestionResult:
    episode_id: str
    status: str
    chunks: int = 0
    entities: int = 0
    relations: int = 0
    mentions: int = 0
    note: str = ""


def ingest_episode(meta: EpisodeMeta, target_tokens: int = 500) -> IngestionResult:
    text = fetch_transcript(meta)
    if not text:
        return IngestionResult(episode_id=meta.id, status="no_transcript")

    loader.upsert_episode(
        {
            "id": meta.id,
            "title": meta.title,
            "published_at": meta.published_at,
            "url": meta.url,
            "summary": meta.summary,
            "duration_s": meta.duration_s,
        }
    )

    chunks = chunk_text(text, episode_id=meta.id, target_tokens=target_tokens)
    chunk_texts = [c.text for c in chunks]
    embeddings = embed_texts(chunk_texts)
    loader.upsert_chunks(
        meta.id,
        [
            {"id": c.id, "text": c.text, "position": c.position, "embedding": emb}
            for c, emb in zip(chunks, embeddings)
        ],
    )

    seen_nodes: dict[str, dict] = {}
    relations: list[dict] = []
    for c in chunks:
        try:
            extraction = extract_from_chunk(c.text)
        except Exception as exc:  # noqa: BLE001 — extractor robustness, not fatal
            log.warning("extract failed for %s chunk %s: %s", meta.id, c.position, exc)
            continue
        for ent in extraction.entities:
            canon = canonicalize(ent.name)
            eid = entity_id(ent.label, canon)
            seen_nodes.setdefault(
                eid,
                {
                    "label": ent.label,
                    "id": eid,
                    "properties": {"name": canon, "description": ent.description},
                },
            )
        for rel in extraction.relations:
            src_canon = canonicalize(rel.source_name)
            dst_canon = canonicalize(rel.target_name)
            src_id = entity_id(rel.source_label, src_canon)
            dst_id = entity_id(rel.target_label, dst_canon)
            seen_nodes.setdefault(
                src_id,
                {"label": rel.source_label, "id": src_id, "properties": {"name": src_canon}},
            )
            seen_nodes.setdefault(
                dst_id,
                {"label": rel.target_label, "id": dst_id, "properties": {"name": dst_canon}},
            )
            relations.append({"source_id": src_id, "type": rel.type, "target_id": dst_id})

    for node in seen_nodes.values():
        loader.upsert_node(node["label"], node["id"], node.get("properties", {}))
    for rel in relations:
        loader.upsert_relation(rel["source_id"], rel["type"], rel["target_id"])
    loader.link_mentions(meta.id, list(seen_nodes.keys()))

    return IngestionResult(
        episode_id=meta.id,
        status="ok",
        chunks=len(chunks),
        entities=len(seen_nodes),
        relations=len(relations),
        mentions=len(seen_nodes),
    )
