from __future__ import annotations

from dataclasses import dataclass

import tiktoken


_ENCODING = tiktoken.get_encoding("cl100k_base")


@dataclass
class Chunk:
    id: str
    text: str
    position: int


def chunk_text(text: str, episode_id: str, target_tokens: int = 500, overlap: int = 50) -> list[Chunk]:
    tokens = _ENCODING.encode(text)
    chunks: list[Chunk] = []
    start = 0
    position = 0
    while start < len(tokens):
        end = min(start + target_tokens, len(tokens))
        chunk_tokens = tokens[start:end]
        chunk_text = _ENCODING.decode(chunk_tokens)
        chunks.append(Chunk(id=f"{episode_id}::chunk::{position}", text=chunk_text, position=position))
        if end == len(tokens):
            break
        start = end - overlap
        position += 1
    return chunks
