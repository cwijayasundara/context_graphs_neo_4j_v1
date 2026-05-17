---
name: graph-query-style
description: When to use semantic search vs full-text vs neighbors vs cypher_read_only
---

# Picking the right tool

| Question shape | First tool |
|---|---|
| "What did people say about X?" | `semantic_search` |
| "Episodes featuring Y" | `keyword_search` → `episodes_about` |
| "How is A connected to B?" | `shortest_path` then `neighbors` |
| "Everything related to N within 2 hops" | `neighbors(id, depth=2)` |
| Exact graph pattern | `cypher_read_only` |

## Composition rules

- Always start with one cheap retrieval (`semantic_search` k=8 or `keyword_search` k=6) to anchor entity ids.
- Use `neighbors` only after you have a node id. Never guess ids — resolve via `keyword_search` first.
- For multi-hop questions, fan out in parallel from the interpreter (`Promise.all`).
- For every claim in the final answer, call `evidence_for` to attach citations.

## When to escalate to `cypher_read_only`

Only when the higher-level tools cannot express the pattern (aggregation, multi-step
filtering with constraints). Keep queries short and parameterized.
