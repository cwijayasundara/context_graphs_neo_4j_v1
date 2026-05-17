"""Idempotent MERGE-based upserts into Neo4j."""

from __future__ import annotations

from typing import Any

from backend.neo4j_client import session


UPSERT_EPISODE = """
MERGE (e:Episode {id: $id})
SET e.title = $title,
    e.published_at = $published_at,
    e.url = $url,
    e.summary = $summary,
    e.duration_s = $duration_s
RETURN e.id AS id
"""


UPSERT_CHUNK = """
MERGE (c:Chunk {id: $id})
SET c.text = $text,
    c.position = $position,
    c.embedding = $embedding
WITH c
MATCH (e:Episode {id: $episode_id})
MERGE (e)-[:HAS_CHUNK {idx: $position}]->(c)
"""


UPSERT_NODE = """
CALL apoc.merge.node([$label], {id: $id}, $on_create, $on_match)
YIELD node
RETURN node.id AS id
"""


UPSERT_RELATION = """
MATCH (a {id: $source_id}), (b {id: $target_id})
CALL apoc.merge.relationship(a, $type, {}, $props, b)
YIELD rel
RETURN type(rel) AS type
"""


UPSERT_MENTIONS = """
MATCH (e:Episode {id: $episode_id}), (n {id: $entity_id})
MERGE (e)-[m:MENTIONS]->(n)
ON CREATE SET m.count = 1
ON MATCH SET m.count = coalesce(m.count, 0) + 1
"""


def upsert_episode(meta: dict[str, Any]) -> str:
    with session() as s:
        row = s.run(UPSERT_EPISODE, **meta).single()
        return row["id"]


def upsert_chunks(episode_id: str, chunks: list[dict[str, Any]]) -> int:
    with session() as s:
        for c in chunks:
            s.run(UPSERT_CHUNK, episode_id=episode_id, **c)
    return len(chunks)


def upsert_node(label: str, id: str, properties: dict[str, Any]) -> str:
    with session() as s:
        row = s.run(
            UPSERT_NODE,
            label=label,
            id=id,
            on_create={**properties, "id": id},
            on_match=properties,
        ).single()
        return row["id"]


def upsert_relation(source_id: str, type: str, target_id: str, props: dict[str, Any] | None = None) -> str:
    with session() as s:
        row = s.run(
            UPSERT_RELATION,
            source_id=source_id,
            target_id=target_id,
            type=type,
            props=props or {},
        ).single()
        return row["type"]


def link_mentions(episode_id: str, entity_ids: list[str]) -> int:
    with session() as s:
        for entity_id in entity_ids:
            s.run(UPSERT_MENTIONS, episode_id=episode_id, entity_id=entity_id)
    return len(entity_ids)
