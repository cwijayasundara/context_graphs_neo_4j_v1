"""One-off: remove non-ChatPRD episodes and orphan-prune the graph.

Removes Episode nodes whose id starts with 'substack:' or 'test::', their
Chunk/Quote children, and any entity nodes that no episode still references.
"""

from __future__ import annotations

from backend.neo4j_client import session


REMOVE_PREFIXES = ("substack:", "test::")


def main() -> None:
    with session() as s:
        print("=== before ===")
        for r in s.run(
            "MATCH (n) RETURN labels(n)[0] AS l, count(n) AS c ORDER BY c DESC"
        ).data():
            print(f"  {r['l']:12} {r['c']}")

        episodes = s.run("MATCH (e:Episode) RETURN e.id AS id ORDER BY e.id").data()
        to_remove = [
            e["id"] for e in episodes if any(e["id"].startswith(p) for p in REMOVE_PREFIXES)
        ]
        print(f"\nepisodes to remove ({len(to_remove)}):")
        for eid in to_remove:
            print(f"  {eid}")
        if not to_remove:
            print("nothing to do")
            return

        deleted_chunks = s.run(
            """
            MATCH (e:Episode)-[:HAS_CHUNK]->(c:Chunk)
            WHERE e.id IN $ids
            DETACH DELETE c
            RETURN count(c) AS n
            """,
            ids=to_remove,
        ).single()["n"]
        deleted_quotes = s.run(
            """
            MATCH (q:Quote)-[:IN]->(e:Episode)
            WHERE e.id IN $ids
            DETACH DELETE q
            RETURN count(q) AS n
            """,
            ids=to_remove,
        ).single()["n"]
        deleted_eps = s.run(
            """
            MATCH (e:Episode) WHERE e.id IN $ids
            DETACH DELETE e
            RETURN count(e) AS n
            """,
            ids=to_remove,
        ).single()["n"]
        print(
            f"\nremoved: episodes={deleted_eps}  chunks={deleted_chunks}  quotes={deleted_quotes}"
        )

        orphans = s.run(
            """
            MATCH (n) WHERE NOT n:Episode AND NOT n:Chunk
            WITH n WHERE NOT (n)<-[:MENTIONS]-(:Episode)
              AND NOT (n)<-[:DISCUSSES]-(:Episode)
              AND NOT (n)-[:HOSTED|GUEST_ON]->(:Episode)
            DETACH DELETE n
            RETURN count(n) AS n
            """
        ).single()["n"]
        print(f"orphan entities pruned: {orphans}")

        print("\n=== after ===")
        for r in s.run(
            "MATCH (n) RETURN labels(n)[0] AS l, count(n) AS c ORDER BY c DESC"
        ).data():
            print(f"  {r['l']:12} {r['c']}")
        print("\nremaining episodes:")
        for r in s.run(
            "MATCH (e:Episode) RETURN e.id AS id, e.title AS title ORDER BY e.id"
        ).data():
            print(f"  {r['id']}: {r['title']}")


if __name__ == "__main__":
    main()
