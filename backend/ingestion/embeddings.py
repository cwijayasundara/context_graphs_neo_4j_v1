from __future__ import annotations

from backend.llm import build_embedder


_BATCH_SIZE = 96


def embed_texts(texts: list[str]) -> list[list[float]]:
    embedder = build_embedder()
    out: list[list[float]] = []
    for i in range(0, len(texts), _BATCH_SIZE):
        out.extend(embedder.embed_documents(texts[i : i + _BATCH_SIZE]))
    return out
