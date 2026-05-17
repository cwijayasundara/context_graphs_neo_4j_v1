from __future__ import annotations

from typing import Any

from backend.context_graph.tools import (
    co_mentioned,
    cypher_read_only,
    episodes_about,
    evidence_for,
    get_node,
    hybrid_search,
    keyword_search,
    neighbors,
    semantic_search,
    shortest_path,
)


RESEARCHER_PROMPT = """Focused researcher subagent. You receive one sub-question and graph
context. Use semantic_search + neighbors + evidence_for in parallel where possible.
Return a short bulleted summary plus the 3-5 most cite-worthy chunks (chunk_id + 1-line
quote). Do not return raw long chunks."""


CRITIC_PROMPT = """Evidence critic. Given a draft claim and supporting evidence, output one
of:
- "Follow-up: <next question>" if a meaningful gap exists.
- "Done." if the evidence is sufficient.
Be specific about what's missing; do not produce open-ended follow-ups."""


SYNTHESIZER_PROMPT = """Synthesizer. Given a bundle of findings, write the final answer in
2-4 concise sections with inline citations [ep::id chunk N]. Mention any low-confidence
claims explicitly. Do not invent entities or dates not present in evidence."""


def build_subagents() -> list[dict[str, Any]]:
    read_tools = [
        semantic_search,
        keyword_search,
        hybrid_search,
        get_node,
        neighbors,
        shortest_path,
        episodes_about,
        co_mentioned,
        evidence_for,
        cypher_read_only,
    ]
    return [
        {
            "name": "researcher",
            "description": "Multi-hop graph traversal for a focused sub-question.",
            "system_prompt": RESEARCHER_PROMPT,
            "tools": read_tools,
        },
        {
            "name": "critic",
            "description": "Checks claims have supporting chunks; proposes follow-ups.",
            "system_prompt": CRITIC_PROMPT,
            "tools": [evidence_for, semantic_search],
        },
        {
            "name": "synthesizer",
            "description": "Final answer composition with inline citations.",
            "system_prompt": SYNTHESIZER_PROMPT,
            "tools": [get_node, episodes_about],
        },
    ]
