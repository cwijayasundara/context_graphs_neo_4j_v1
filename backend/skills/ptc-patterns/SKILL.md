---
name: ptc-patterns
description: Canonical QuickJS interpreter patterns for fan-out, frontier queues, and dedupe
---

# Fan-out (bounded parallel)

```javascript
const BATCH = 6;
const out = [];
for (let i = 0; i < items.length; i += BATCH) {
  const slice = items.slice(i, i + BATCH);
  const r = await Promise.all(slice.map(x => tools.some_tool({ ...x })));
  out.push(...r);
}
```

# Frontier queue with depth limit

```javascript
const frontier = [seedQuestion];
const findings = [];
const seen = new Set();
while (frontier.length && findings.length < 4) {
  const q = frontier.shift();
  if (seen.has(q)) continue;
  seen.add(q);
  const ev = await tools.evidence_for({ claim: q, k: 4 });
  findings.push({ q, ev });
  const note = await tools.task({
    description: `Suggest one "Follow-up: ..." or "Done.":\n${JSON.stringify(ev).slice(0, 1200)}`,
    subagent_type: "critic",
  });
  const m = note.match(/Follow-up:\s*(.+)/);
  if (m) frontier.push(m[1].trim());
}
```

# Compact-return discipline

Return only what the model needs to write the final answer. Specifically:
- Entity ids and names, never full chunk text.
- Top-N (3-6) evidence rows, each truncated to ~200 chars.
- Counts and labels for subgraph nodes; no embeddings.

# Anti-patterns

- ❌ `return chunks;` where each chunk has 2k characters of text. Truncate first.
- ❌ Unbounded `while` without a `findings.length < N` ceiling.
- ❌ Sequential `for` loops where `Promise.all` would work.
