"""FastAPI server: chat endpoint streams deepagents events to the frontend over SSE.

Also exposes /graph/* read-only endpoints so the frontend can render the subgraph
that accompanies each answer.
"""

from __future__ import annotations

import asyncio
from itertools import count
import json
import logging
from time import perf_counter
from typing import Any, AsyncIterator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.load.serializable import Serializable
from langchain_core.messages import BaseMessage
from langgraph.errors import GraphRecursionError
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse
import uvicorn

from backend.context_graph.api import ContextGraph
from backend.retrieval.agent import build_agent
from backend.settings import get_settings


log = logging.getLogger("uvicorn.error")
RECURSION_LIMIT = 50
_request_ids = count(1)


def _event_default(obj: Any) -> Any:
    """JSON fallback for langchain message chunks and other Pydantic models.

    Without this, `json.dumps(event, default=_event_default)` stringifies AIMessageChunk via
    `__str__` (e.g. "content='...' additional_kwargs={}"), which makes the SSE
    payload unparseable on the frontend. We dump to a proper dict instead.
    """
    if isinstance(obj, BaseMessage):
        return obj.model_dump()
    if isinstance(obj, Serializable):
        return obj.model_dump()
    if isinstance(obj, BaseModel):
        return obj.model_dump()
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    return str(obj)


def _preview(value: str, limit: int = 160) -> str:
    collapsed = " ".join(value.split())
    if len(collapsed) <= limit:
        return collapsed
    return f"{collapsed[: limit - 1]}..."


def _chunk_text(event: dict[str, Any]) -> str:
    chunk = event.get("data", {}).get("chunk")
    if not chunk:
        return ""
    if isinstance(chunk, str):
        return chunk
    content = chunk.get("content") if isinstance(chunk, dict) else getattr(chunk, "content", None)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            part if isinstance(part, str) else str(part.get("text", ""))
            for part in content
            if isinstance(part, str) or isinstance(part, dict)
        )
    return ""


def _stream_event_summary(event: dict[str, Any]) -> str:
    event_name = str(event.get("event", "message"))
    metadata = event.get("metadata") if isinstance(event.get("metadata"), dict) else {}
    node = metadata.get("langgraph_node") or event.get("name")
    parts = [f"event={event_name}"]
    if node:
        parts.append(f"node={node}")
    if event_name.startswith("on_tool_"):
        tool = event.get("name")
        if tool:
            parts.append(f"tool={tool}")
    token_text = _chunk_text(event)
    if token_text:
        parts.append(f"token_chars={len(token_text)}")
    return " ".join(parts)


app = FastAPI(title="LennyGraph API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_agent = None
_graph = ContextGraph()


def _get_agent() -> Any:
    global _agent
    if _agent is None:
        _agent, notes = build_agent()
        log.info("retrieval agent ready: %s", notes)
    return _agent


class ChatRequest(BaseModel):
    message: str
    thread_id: str = "demo"


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat")
async def chat(req: ChatRequest, request: Request) -> EventSourceResponse:
    request_id = f"chat-{next(_request_ids)}"
    client = f"{request.client.host}:{request.client.port}" if request.client else "unknown"
    log.info(
        "%s accepted client=%s thread_id=%s message=%r",
        request_id,
        client,
        req.thread_id,
        _preview(req.message),
    )
    agent = _get_agent()

    async def event_stream() -> AsyncIterator[dict[str, str]]:
        started = perf_counter()
        event_counts: dict[str, int] = {}
        token_chars = 0
        first_token_at: float | None = None
        disconnected = False
        config = {
            "configurable": {"thread_id": req.thread_id},
            "recursion_limit": RECURSION_LIMIT,
        }
        payload = {"messages": [{"role": "user", "content": req.message}]}
        try:
            async for event in agent.astream_events(payload, config=config):
                if await request.is_disconnected():
                    disconnected = True
                    log.warning(
                        "%s client_disconnected elapsed=%.2fs counts=%s token_chars=%s",
                        request_id,
                        perf_counter() - started,
                        event_counts,
                        token_chars,
                    )
                    break

                event_name = str(event.get("event", "message"))
                event_counts[event_name] = event_counts.get(event_name, 0) + 1
                summary = _stream_event_summary(event)
                if event_name.startswith("on_tool_"):
                    log.info("%s %s elapsed=%.2fs", request_id, summary, perf_counter() - started)

                token_text = _chunk_text(event)
                if token_text:
                    token_chars += len(token_text)
                    if first_token_at is None:
                        first_token_at = perf_counter() - started
                        log.info(
                            "%s first_token elapsed=%.2fs summary=%s",
                            request_id,
                            first_token_at,
                            summary,
                        )

                yield {
                    "event": event_name,
                    "data": json.dumps(event, default=_event_default),
                }
        except GraphRecursionError as exc:
            log.warning("%s recursion_limit elapsed=%.2fs error=%s", request_id, perf_counter() - started, exc)
            yield {
                "event": "error",
                "data": json.dumps(
                    {
                        "code": "recursion_limit",
                        "message": (
                            f"Agent exceeded {RECURSION_LIMIT} steps without a final answer. "
                            "The graph may not have enough material on this topic, or the question is too open-ended. "
                            "Try a more specific query, or ingest more episodes."
                        ),
                    }
                ),
            }
        except asyncio.CancelledError:
            disconnected = True
            log.warning(
                "%s stream_cancelled elapsed=%.2fs counts=%s token_chars=%s",
                request_id,
                perf_counter() - started,
                event_counts,
                token_chars,
            )
            raise
        except Exception as exc:  # noqa: BLE001 — surface as SSE error rather than 500
            log.exception("%s stream_failed elapsed=%.2fs", request_id, perf_counter() - started)
            yield {
                "event": "error",
                "data": json.dumps({"code": "internal", "message": str(exc)}),
            }
        finally:
            elapsed = perf_counter() - started
            log.info(
                "%s completed status=%s elapsed=%.2fs events=%s token_chars=%s first_token=%.2fs",
                request_id,
                "client_disconnected" if disconnected else "ok",
                elapsed,
                event_counts,
                token_chars,
                first_token_at if first_token_at is not None else -1,
            )
            if not disconnected:
                yield {"event": "done", "data": "{}"}

    return EventSourceResponse(event_stream())


@app.get("/graph/node/{node_id}")
def graph_node(node_id: str) -> dict[str, Any] | None:
    return _graph.get_node(node_id)


@app.get("/graph/neighbors/{node_id}")
def graph_neighbors(node_id: str, depth: int = 1) -> dict[str, Any]:
    return _graph.neighbors(node_id, depth=depth)


@app.get("/graph/episodes/{node_id}")
def graph_episodes(node_id: str, limit: int = 5) -> list[dict[str, Any]]:
    return _graph.episodes_about(node_id, limit=limit)


@app.post("/graph/search")
def graph_search(req: dict[str, Any]) -> list[dict[str, Any]]:
    query = req.get("query", "")
    k = int(req.get("k", 10))
    return _graph.hybrid_search(query, k=k)


def main() -> None:
    s = get_settings()
    uvicorn.run("backend.retrieval.server:app", host=s.host, port=s.port, reload=False)


if __name__ == "__main__":
    main()
