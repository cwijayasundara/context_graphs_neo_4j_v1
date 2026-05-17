"""Fetch episode list and transcripts from the ChatPRD/lennys-podcast-transcripts repo.

Each episode lives at episodes/<slug>/transcript.md with a YAML frontmatter block
containing guest, title, youtube_url, publish_date, duration_seconds, description,
and keywords. We parse the frontmatter for structured metadata and use the markdown
body as the transcript text.

Caches transcripts and the episode index under data/transcripts/.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path

import httpx
import yaml

from backend.settings import get_settings


GITHUB_OWNER = "ChatPRD"
GITHUB_REPO = "lennys-podcast-transcripts"
GITHUB_BRANCH = "main"
EPISODES_DIR = "episodes"

_LIST_URL = (
    f"https://api.github.com/repos/{GITHUB_OWNER}/{GITHUB_REPO}/contents/{EPISODES_DIR}"
    f"?ref={GITHUB_BRANCH}"
)
_RAW_URL_TEMPLATE = (
    f"https://raw.githubusercontent.com/{GITHUB_OWNER}/{GITHUB_REPO}/{GITHUB_BRANCH}"
    f"/{EPISODES_DIR}/{{slug}}/transcript.md"
)

_FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n(.*)\Z", re.DOTALL)


@dataclass
class EpisodeMeta:
    id: str
    title: str
    published_at: str
    url: str
    audio_url: str | None
    duration_s: int | None
    summary: str | None
    guest: str | None = None
    keywords: list[str] | None = None


def _cache_dir() -> Path:
    path = get_settings().project_root / "data" / "transcripts"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _client() -> httpx.Client:
    headers = {"User-Agent": "LennyGraph/0.1", "Accept": "application/vnd.github+json"}
    return httpx.Client(follow_redirects=True, timeout=30, headers=headers)


@lru_cache(maxsize=1)
def list_episode_slugs() -> tuple[str, ...]:
    """List all episode slug directories in the ChatPRD repo, sorted ascending."""
    with _client() as client:
        resp = client.get(_LIST_URL)
        resp.raise_for_status()
        entries = resp.json()
    slugs = sorted(e["name"] for e in entries if e.get("type") == "dir")
    return tuple(slugs)


def fetch_episode_list(slugs: list[str] | None = None) -> list[EpisodeMeta]:
    """Return EpisodeMeta entries for the given slugs (or ALL if None).

    Per-episode metadata is cached on disk under data/transcripts/_meta/<slug>.json
    so a re-run only re-hits GitHub for new slugs. Passing slugs=None will fetch
    metadata for every episode in the repo (303+ HTTP calls); prefer passing the
    subset you actually need.
    """
    target = list(slugs) if slugs is not None else list(list_episode_slugs())
    meta_dir = _cache_dir() / "_meta"
    meta_dir.mkdir(parents=True, exist_ok=True)

    episodes: list[EpisodeMeta] = []
    for slug in target:
        cached = meta_dir / f"{slug}.json"
        if cached.exists():
            try:
                episodes.append(EpisodeMeta(**json.loads(cached.read_text())))
                continue
            except (json.JSONDecodeError, TypeError):
                pass
        try:
            meta, _ = _fetch_and_parse(slug)
        except Exception:
            continue
        cached.write_text(json.dumps(asdict(meta), indent=2), encoding="utf-8")
        episodes.append(meta)
    return episodes


def fetch_transcript(episode: EpisodeMeta) -> str | None:
    """Return the transcript body for an episode, fetching + caching if needed."""
    slug = _slug_from_id(episode.id)
    cache_path = _cache_dir() / f"{slug}.md"
    if cache_path.exists():
        body = cache_path.read_text(encoding="utf-8")
        return body or None
    try:
        _, body = _fetch_and_parse(slug)
    except Exception:
        return None
    cache_path.write_text(body, encoding="utf-8")
    return body or None


def _fetch_and_parse(slug: str) -> tuple[EpisodeMeta, str]:
    """Download a transcript.md and return (EpisodeMeta, body)."""
    url = _RAW_URL_TEMPLATE.format(slug=slug)
    with _client() as client:
        resp = client.get(url)
        resp.raise_for_status()
        text = resp.text

    match = _FRONTMATTER_RE.match(text)
    if match:
        front = yaml.safe_load(match.group(1)) or {}
        body = match.group(2).strip()
    else:
        front = {}
        body = text.strip()

    duration_s_raw = front.get("duration_seconds")
    try:
        duration_s = int(float(duration_s_raw)) if duration_s_raw is not None else None
    except (TypeError, ValueError):
        duration_s = None

    publish_date = str(front.get("publish_date") or "")
    title = str(front.get("title") or slug.replace("-", " ").title())
    guest = front.get("guest")
    keywords = front.get("keywords") or []
    if not isinstance(keywords, list):
        keywords = [str(keywords)]

    meta = EpisodeMeta(
        id=_episode_id(slug),
        title=title,
        published_at=publish_date,
        url=str(front.get("youtube_url") or f"https://github.com/{GITHUB_OWNER}/{GITHUB_REPO}/tree/{GITHUB_BRANCH}/{EPISODES_DIR}/{slug}"),
        audio_url=None,
        duration_s=duration_s,
        summary=str(front.get("description")) if front.get("description") else None,
        guest=str(guest) if guest else None,
        keywords=[str(k) for k in keywords],
    )
    return meta, body


def _episode_id(slug: str) -> str:
    return f"lenny::{slug}"


def _slug_from_id(episode_id: str) -> str:
    if episode_id.startswith("lenny::"):
        return episode_id.split("::", 1)[1]
    return episode_id


def write_episode_index(episodes: list[EpisodeMeta]) -> Path:
    path = _cache_dir() / "_index.json"
    path.write_text(json.dumps([asdict(e) for e in episodes], indent=2), encoding="utf-8")
    return path
