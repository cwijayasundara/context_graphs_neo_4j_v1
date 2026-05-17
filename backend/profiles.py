from __future__ import annotations

from deepagents.profiles import register_harness_profile
from deepagents.profiles.harness.harness_profiles import HarnessProfile


_RETRIEVAL_SUFFIX = (
    "\nLennyGraph retrieval harness:\n"
    "- Use the QuickJS interpreter for any traversal that needs more than 2 tool calls,\n"
    "  fan-out across entities, dedupe, or a frontier queue.\n"
    "- Tool args must be compact JSON; tool results must be summarized in the interpreter,\n"
    "  not pasted into model context.\n"
    "- Cite every claim with episode id + chunk id. Keep raw chunk text in the interpreter.\n"
)


_INGESTION_SUFFIX = (
    "\nLennyGraph ingestion harness:\n"
    "- Drive episode processing from the interpreter. Use Promise.all for bounded-parallel\n"
    "  extraction across chunk batches.\n"
    "- Resolve aliases before upserting nodes. Surface ambiguous matches as new entities only\n"
    "  when confidence is high; otherwise queue for human review via the aliases tool.\n"
    "- Emit a one-line status summary per episode at completion; keep raw outputs in the interpreter.\n"
)


def register_profiles() -> None:
    retrieval = HarnessProfile(system_prompt_suffix=_RETRIEVAL_SUFFIX)
    ingestion = HarnessProfile(system_prompt_suffix=_INGESTION_SUFFIX)

    for key in ("openai:kimi-k2.6", "kimi-k2.6"):
        register_harness_profile(key, retrieval)
    for key in ("openai:gpt-5.4-mini", "gpt-5.4-mini"):
        register_harness_profile(key, ingestion)
