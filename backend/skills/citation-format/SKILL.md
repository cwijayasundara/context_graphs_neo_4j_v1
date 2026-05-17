---
name: citation-format
description: Required citation format for every claim in the final answer
---

# Format

`[ep::<episode_id> chunk <position>]` — inline, immediately after the claim.

For multiple citations: `[ep::a chunk 3; ep::b chunk 7]`.

# Rules

- Every non-trivial sentence needs at least one citation.
- Never cite a chunk you did not retrieve via `evidence_for`, `semantic_search`, or
  `hybrid_search` in the current turn.
- If a claim is restated background (not in retrieved chunks), prefix it with
  "Background: " and omit the citation rather than fabricating one.
- Quote sparingly. Inline quotes must be under 200 characters.

# Anti-patterns

- ❌ Citing the episode without a chunk position.
- ❌ Reusing a citation from a previous turn that wasn't re-retrieved this turn.
- ❌ Generic citations like `[source: Lenny's Podcast]`.
