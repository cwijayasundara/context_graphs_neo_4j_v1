"""Structured-output entity/relation extraction with gpt-5.4-mini.

Used by the `extract_entities` PTC tool. Schema is deliberately small to keep
the extraction reliable across very different episodes.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from backend.llm import build_gpt_mini


Label = Literal["Person", "Company", "Product", "Concept", "Topic"]


class EntityOut(BaseModel):
    name: str
    label: Label
    description: str | None = None
    aliases: list[str] = Field(default_factory=list)


class RelationOut(BaseModel):
    source_name: str
    source_label: Label
    target_name: str
    target_label: Label
    type: str = Field(description="UPPER_SNAKE relation, e.g. WORKS_AT, FOUNDED, MENTIONS, RELATED_TO")
    description: str | None = None


class QuoteOut(BaseModel):
    text: str
    speaker_name: str | None = None


class Extraction(BaseModel):
    entities: list[EntityOut] = Field(default_factory=list)
    relations: list[RelationOut] = Field(default_factory=list)
    quotes: list[QuoteOut] = Field(default_factory=list)


_SYSTEM = (
    "You extract a knowledge graph from a single podcast transcript chunk. "
    "Be precise: only emit entities/relations that are explicitly grounded in this chunk. "
    "Use canonical names (no titles/honorifics). Prefer Concept for ideas/frameworks "
    "(PMF, growth loops, retention curves), Topic for high-level themes. "
    "Emit at most 3-4 quotes per chunk, only if memorable and self-contained."
)


def extract_from_chunk(chunk_text: str) -> Extraction:
    model = build_gpt_mini().with_structured_output(Extraction)
    return model.invoke([
        {"role": "system", "content": _SYSTEM},
        {"role": "user", "content": chunk_text},
    ])
