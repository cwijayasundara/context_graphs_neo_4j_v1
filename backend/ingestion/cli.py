"""CLI entry point: `lennygraph-ingest --limit 5`."""

from __future__ import annotations

import argparse

from backend.ingestion.agent import build_agent
from backend.ingestion.prompts import build_user_prompt
from backend.neo4j_client import run_init_cypher
from backend.settings import get_settings


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=5, help="Max episodes to ingest this run.")
    parser.add_argument("--init-schema", action="store_true", help="Run neo4j/init.cypher first.")
    parser.add_argument("--thread-id", default="ingest-cli")
    args = parser.parse_args()

    if args.init_schema:
        init_path = get_settings().project_root / "neo4j" / "init.cypher"
        run_init_cypher(init_path)
        print(f"Applied schema from {init_path}")

    agent = build_agent()
    result = agent.invoke(
        {"messages": [{"role": "user", "content": build_user_prompt(args.limit)}]},
        config={"configurable": {"thread_id": args.thread_id}},
    )

    final = result["messages"][-1] if isinstance(result, dict) and "messages" in result else result
    content = getattr(final, "content", final)
    print(content)


if __name__ == "__main__":
    main()
