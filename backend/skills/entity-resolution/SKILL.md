---
name: entity-resolution
description: How to canonicalize entity names during ingestion and how to disambiguate at query time
---

# Ingestion: always resolve before upsert

1. Call `resolve_entity({ name, label })` for every entity name produced by extraction.
2. Use the returned `id` as the node identifier (it embeds the label + normalized name).
3. Two extractions producing different surface forms of the same canonical name will MERGE
   onto the same node.

## Curated aliases

`data/aliases.yaml` holds canonical → [aliases] mappings. Add entries here only after
two or more independent extractions disagree on a name. Do not invent aliases from a
single chunk.

## Ambiguous names

If two distinct people share a first/last name pair (e.g., "Brian Chesky" vs another "Brian
C."), prefer disambiguation by company affiliation in the same chunk. If unresolvable, emit
two entities and flag in the response — do not silently merge.

# Retrieval: disambiguating user queries

When the user mentions a name with no context:
1. Run `keyword_search` with that name.
2. If multiple candidates return, pick the highest-degree node and mention in the response
   that you chose between candidates.
