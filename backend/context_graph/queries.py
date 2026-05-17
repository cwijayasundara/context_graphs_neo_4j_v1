"""Parameterized Cypher queries used by the Context-Graph API.

Keep the strings here so query shape is auditable and reusable across the
Python API, the @tool wrappers, and the MCP server.
"""

from __future__ import annotations


SEMANTIC_SEARCH_CHUNKS = """
CALL db.index.vector.queryNodes('chunk_embedding', $k, $embedding)
YIELD node AS c, score
MATCH (e:Episode)-[:HAS_CHUNK]->(c)
RETURN c.id AS chunk_id, c.text AS text, c.position AS position,
       e.id AS episode_id, e.title AS episode_title, score
ORDER BY score DESC
"""


KEYWORD_SEARCH_NODES = """
CALL db.index.fulltext.queryNodes('entity_fulltext', $query)
YIELD node, score
WHERE $labels IS NULL OR any(label IN labels(node) WHERE label IN $labels)
RETURN node.id AS id, labels(node) AS labels, node.name AS name, score
ORDER BY score DESC
LIMIT $k
"""


GET_NODE = """
MATCH (n {id: $id})
RETURN n {.*, _labels: labels(n)} AS node
"""


NEIGHBORS = """
MATCH (n {id: $id})
CALL apoc.path.subgraphAll(n, {
  maxLevel: $depth,
  relationshipFilter: $rel_filter,
  bfs: true
}) YIELD nodes, relationships
RETURN [x IN nodes | x {.*, _labels: labels(x)}] AS nodes,
       [r IN relationships | {
         id: toString(elementId(r)),
         type: type(r),
         start: startNode(r).id,
         end: endNode(r).id,
         props: properties(r)
       }] AS edges
"""


SHORTEST_PATH = """
MATCH (a {id: $a}), (b {id: $b}),
      path = shortestPath((a)-[*..10]-(b))
WHERE length(path) <= $max_depth
RETURN [n IN nodes(path) | n {.*, _labels: labels(n)}] AS nodes,
       [r IN relationships(path) | {
         id: toString(elementId(r)),
         type: type(r),
         start: startNode(r).id,
         end: endNode(r).id,
         props: properties(r)
       }] AS edges
"""


EPISODES_ABOUT = """
MATCH (n {id: $id})<-[:MENTIONS|DISCUSSES]-(e:Episode)
RETURN e.id AS id, e.title AS title, e.published_at AS published_at, e.url AS url
ORDER BY e.published_at DESC
LIMIT $limit
"""


CO_MENTIONED = """
MATCH (a {id: $a})<-[:MENTIONS]-(e:Episode)-[:MENTIONS]->(b {id: $b})
RETURN DISTINCT e.id AS id, e.title AS title, e.published_at AS published_at, e.url AS url
ORDER BY e.published_at DESC
"""


EVIDENCE_FOR = """
CALL db.index.vector.queryNodes('chunk_embedding', $k, $embedding)
YIELD node AS c, score
MATCH (e:Episode)-[:HAS_CHUNK]->(c)
RETURN c.id AS chunk_id, c.text AS text, c.position AS position,
       e.id AS episode_id, e.title AS episode_title,
       e.url AS episode_url, score
ORDER BY score DESC
"""
