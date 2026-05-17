"""Entity resolution: alias map + simple normalization.

Curated aliases live in data/aliases.yaml. Unknown names are normalized and
returned as-is; the agent decides when to expand or queue for review.
"""

from __future__ import annotations

import re
from functools import lru_cache

import yaml

from backend.settings import get_settings


@lru_cache(maxsize=1)
def _alias_map() -> dict[str, str]:
    path = get_settings().project_root / "data" / "aliases.yaml"
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    out: dict[str, str] = {}
    for canonical, aliases in data.items():
        out[_normalize(canonical)] = canonical
        for alias in aliases or []:
            out[_normalize(alias)] = canonical
    return out


def _normalize(name: str) -> str:
    cleaned = re.sub(r"\s+", " ", name).strip().lower()
    cleaned = re.sub(r"[^\w\s\-]", "", cleaned)
    return cleaned


def canonicalize(name: str) -> str:
    """Return the canonical form of `name` if known, else the trimmed input."""
    return _alias_map().get(_normalize(name), name.strip())


def entity_id(label: str, canonical_name: str) -> str:
    return f"{label.lower()}::{_normalize(canonical_name)}"
