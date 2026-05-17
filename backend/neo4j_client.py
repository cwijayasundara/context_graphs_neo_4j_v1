from __future__ import annotations

from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from typing import Iterator

from neo4j import Driver, GraphDatabase, Session

from backend.settings import get_settings


@lru_cache(maxsize=1)
def get_driver() -> Driver:
    s = get_settings()
    return GraphDatabase.driver(s.neo4j_uri, auth=(s.neo4j_user, s.neo4j_password))


@contextmanager
def session() -> Iterator[Session]:
    driver = get_driver()
    s = get_settings()
    with driver.session(database=s.neo4j_database) as sess:
        yield sess


def run_init_cypher(init_path: Path) -> None:
    """Run statements in init.cypher idempotently. Splits on `;` at line ends."""
    text = init_path.read_text(encoding="utf-8")
    statements = [stmt.strip() for stmt in text.split(";\n") if stmt.strip()]
    with session() as sess:
        for stmt in statements:
            sess.run(stmt)


def close_driver() -> None:
    try:
        get_driver().close()
    finally:
        get_driver.cache_clear()
