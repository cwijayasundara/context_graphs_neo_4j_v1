"""Ingestion deep agent — gpt-5.4-mini + QuickJS PTC over graph-mutation tools."""

from __future__ import annotations

import inspect
from typing import Any

from deepagents import create_deep_agent

from backend.ingestion.prompts import INGESTION_SYSTEM_PROMPT
from backend.ingestion.tools import all_tools
from backend.llm import build_gpt_mini
from backend.profiles import register_profiles


def _interpreter_middleware(tools: list[Any]) -> Any:
    try:
        from langchain_quickjs import REPLMiddleware

        return REPLMiddleware()
    except (ImportError, AttributeError):
        from langchain_quickjs.middleware import CodeInterpreterMiddleware

        return CodeInterpreterMiddleware(ptc=tools)


def build_agent() -> Any:
    register_profiles()
    tools = all_tools()
    middleware = [_interpreter_middleware(tools)]

    kwargs: dict[str, Any] = {
        "model": build_gpt_mini(),
        "tools": tools,
        "system_prompt": INGESTION_SYSTEM_PROMPT,
        "middleware": middleware,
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
    return create_deep_agent(**supported)
