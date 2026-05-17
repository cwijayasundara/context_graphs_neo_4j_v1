"""Retrieval deep agent — kimi-k2.6 + QuickJS PTC over Context-Graph tools."""

from __future__ import annotations

import inspect
import os
from pathlib import Path
from typing import Any

from deepagents import create_deep_agent

from backend.context_graph.tools import all_tools
from backend.llm import build_retrieval_llm
from backend.profiles import register_profiles
from backend.retrieval.prompts import RETRIEVAL_SYSTEM_PROMPT
from backend.retrieval.subagents import build_subagents
from backend.settings import get_settings


def _interpreter_middleware(tools: list[Any]) -> Any:
    try:
        from langchain_quickjs import REPLMiddleware

        return REPLMiddleware()
    except (ImportError, AttributeError):
        from langchain_quickjs.middleware import CodeInterpreterMiddleware

        return CodeInterpreterMiddleware(ptc=tools)


def _backend() -> tuple[Any, str]:
    from deepagents.backends import ContextHubBackend, StateBackend

    if os.getenv("LANGSMITH_API_KEY"):
        return ContextHubBackend("lennygraph"), "ContextHubBackend"
    return StateBackend(), "StateBackend (local)"


def _checkpointer() -> Any:
    from langgraph.checkpoint.memory import InMemorySaver

    return InMemorySaver()


def _skill_paths() -> list[str]:
    root: Path = get_settings().project_root / "backend" / "skills"
    return [
        str(root / "graph-query-style"),
        str(root / "entity-resolution"),
        str(root / "citation-format"),
        str(root / "ptc-patterns"),
    ]


def build_agent() -> tuple[Any, list[str]]:
    register_profiles()
    tools = all_tools()
    middleware = [_interpreter_middleware(tools)]
    subagents = build_subagents()
    backend, backend_note = _backend()

    kwargs: dict[str, Any] = {
        "model": build_retrieval_llm(),
        "tools": tools,
        "system_prompt": RETRIEVAL_SYSTEM_PROMPT,
        "middleware": middleware,
        "subagents": subagents,
        "backend": backend,
        "checkpointer": _checkpointer(),
        "skills": _skill_paths(),
    }
    signature = inspect.signature(create_deep_agent)
    accepts_kwargs = any(
        param.kind is inspect.Parameter.VAR_KEYWORD for param in signature.parameters.values()
    )
    supported = (
        kwargs
        if accepts_kwargs
        else {name: value for name, value in kwargs.items() if name in signature.parameters}
    )
    return create_deep_agent(**supported), [
        f"backend={backend_note}",
        f"subagents={[s['name'] for s in subagents]}",
        "interpreter=QuickJS (PTC)",
    ]
