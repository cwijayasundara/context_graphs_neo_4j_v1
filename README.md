# LennyGraph

An agentic **context graph** built from Lenny's Newsletter podcast transcripts. Two LLM-driven agents — one for ingestion, one for retrieval — collaborate over a single Neo4j graph that any agent can query as context.

Inspired by Neo4j's [context-graph-demo](https://github.com/johnymontana/context-graph-demo) and the [agentic context graphs](https://neo4j.com/blog/agentic-ai/hands-on-with-context-graphs-and-neo4j/) blog post. Rebuilt on top of [LangChain deepagents 0.6](https://www.langchain.com/blog/deep-agents-0-6) with the QuickJS code interpreter and Programmatic Tool Calling (PTC).

## What it does

Lenny's Newsletter ships ~250 podcast episodes of long-form interviews with product, growth, and engineering leaders. LennyGraph:

1. **Ingests** episode transcripts (unstructured), RSS metadata (structured), and curated company/people profiles (enterprise-like) into a Neo4j knowledge graph.
2. **Exposes** a typed Context-Graph API (semantic search, neighbor traversal, shortest path, evidence retrieval) both as Python tools and as an MCP server.
3. **Answers** user questions through a deep agent that drives the API via QuickJS — fanning out queries in parallel, maintaining a frontier queue of follow-ups, and returning compact synthesized evidence with chunk-level citations.

## Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                Frontend (React + Vite + Neo4j NVL)               │
│      Chat pane  │  Graph canvas  │  Citations / episode panel    │
└────────────────────────┬─────────────────────────────────────────┘
                         │ SSE  —  stream_events(version="v3")
┌────────────────────────▼─────────────────────────────────────────┐
│           Retrieval Deep Agent  (Moonshot kimi-k2.6)             │
│   create_deep_agent(                                             │
│     model=kimi,                                                  │
│     middleware=[CodeInterpreterMiddleware(ptc=cg_tools)],        │
│     subagents=[researcher, critic, synthesizer],                 │
│     backend=ContextHubBackend  (or StateBackend),                │
│     checkpointer=InMemorySaver  (DeltaChannel-aware)             │
│   )                                                              │
└────────────────────────┬─────────────────────────────────────────┘
                         │ Python tools (PTC)  +  MCP server
┌────────────────────────▼─────────────────────────────────────────┐
│   Context-Graph API                                              │
│   semantic_search · keyword_search · hybrid_search               │
│   neighbors · shortest_path · co_mentioned                       │
│   episodes_about · evidence_for · cypher_read_only               │
└──────┬───────────────────────────┬───────────────────────────────┘
       │ Cypher                    │ vector index
┌──────▼───────────────────────────▼───────────────────────────────┐
│            Neo4j Community 5.x   (graph + native vector)         │
└──────▲───────────────────────────────────────────────────────────┘
       │ MERGE upserts (idempotent)
┌──────┴───────────────────────────────────────────────────────────┐
│            Ingestion Deep Agent  (OpenAI gpt-5.4-mini)           │
│   create_deep_agent(model=gpt-5.4-mini,                          │
│                     tools=[ingest_one_episode, …],               │
│                     middleware=[CodeInterpreterMiddleware(...)]) │
│                                                                  │
│   Per episode pipeline (Python):                                 │
│     fetch RSS → scrape Substack → tiktoken chunk →               │
│     OpenAI text-embedding-3-small → gpt-5.4-mini extraction →    │
│     alias resolve → MERGE nodes + relations + MENTIONS edges     │
└──────────────────────────────────────────────────────────────────┘
```

### Two models, two providers

| Agent       | LLM                        | Provider       | Role                                  |
|-------------|----------------------------|----------------|---------------------------------------|
| Retrieval   | `kimi-k2.6`                | Moonshot       | Online Q&A over the graph             |
| Ingestion   | `gpt-5.4-mini`             | OpenAI         | Structured entity/relation extraction |
| Embeddings  | `text-embedding-3-small`   | OpenAI         | 1536-d chunk + concept vectors        |

No Claude models. Both deep agents use the QuickJS interpreter middleware so they can fan out tool calls and return only compact evidence to model context.

### Graph schema (ontology)

Nodes: `Episode`, `Chunk`, `Person`, `Company`, `Product`, `Topic`, `Concept`, `Quote`.

Key relationships: `HOSTED`, `GUEST_ON`, `WORKS_AT`, `FOUNDED`, `MAKES`, `DISCUSSES`, `MENTIONS`, `HAS_CHUNK`, `RELATED_TO`, `SAID`/`IN`.

All ids are stable `<label>::<normalized-name>` strings so re-runs MERGE cleanly. Vector indexes on `Chunk.embedding` and `Concept.embedding` (1536-d, cosine). Full-text index over entity names + episode titles.

### Deep Agents 0.6 features wired in

| Feature                | Where it lives                                                   |
|------------------------|------------------------------------------------------------------|
| `CodeInterpreterMiddleware` (QuickJS) + PTC | Both agents (`backend/{retrieval,ingestion}/agent.py`) |
| `HarnessProfile`       | `backend/profiles.py` — registered for `openai:kimi-k2.6` and `openai:gpt-5.4-mini` |
| Sync subagents         | `backend/retrieval/subagents.py` (`researcher`/`critic`/`synthesizer`) |
| `ContextHubBackend`    | Activated when `LANGSMITH_API_KEY` is set; else `StateBackend`   |
| DeltaChannel checkpoint detection | `backend/retrieval/agent.py` `_checkpointer()`        |
| `astream_events(version="v3")` | SSE bridge in `backend/retrieval/server.py`              |
| Skills                 | `backend/skills/{graph-query-style,entity-resolution,citation-format,ptc-patterns}` |
| MCP server             | `backend/context_graph/mcp_server.py` — same tools as PTC        |

## Prerequisites

- macOS or Linux with **Docker** running (for Neo4j)
- **Python 3.11+** and **uv** (`brew install uv` or [astral.sh/uv](https://docs.astral.sh/uv/))
- **Node 18+** and **npm**
- API keys for **Moonshot** (Kimi) and **OpenAI** (gpt-5.4-mini + embeddings)

## Setup

```bash
# 1. Configure secrets
cp .env.example .env
# Edit .env — fill in MOONSHOT_API_KEY and OPENAI_API_KEY.

# 2. Start Neo4j
docker compose up -d neo4j
# Wait ~30s for the healthcheck; Neo4j Browser is at http://localhost:7474

# 3. Install Python deps
uv sync

# 4. Apply the schema (constraints + vector + full-text indexes)
uv run python -c "
from backend.neo4j_client import run_init_cypher
from backend.settings import get_settings
run_init_cypher(get_settings().project_root / 'neo4j' / 'init.cypher')
"

# 5. Install frontend deps
cd frontend && npm install && cd ..
```

## Run

### Ingest a few episodes

```bash
uv run python -m backend.ingestion.cli --limit 3
```

The ingestion agent will call `list_episodes_pending`, then `ingest_one_episode` for each pending id (fetch → chunk → embed → extract → upsert). Reports one line per episode with real counts. Idempotent on re-run.

### Start the retrieval API

```bash
uv run python -m backend.retrieval.server
# Listens on :8000.  Health:  curl http://localhost:8000/healthz
```

### Start the frontend

```bash
cd frontend && npm run dev
# Open http://localhost:5173
```

### Ask a question

In the chat pane, type something like:

> *What's the Lean Startup approach to building companies that withstand any era?*

The retrieval agent will:
1. Call `evidence_for` / `semantic_search` against the graph
2. Stream tokens back over SSE
3. Inline citations in the format `[ep::<episode_id> chunk <N>]`
4. The right-side canvas renders the subgraph touched by the answer
5. The far-right panel shows the supporting chunks

### Or query directly

```bash
# Hybrid vector + keyword search
curl -s -X POST http://localhost:8000/graph/search \
  -H "Content-Type: application/json" \
  -d '{"query":"growth loops","k":5}' | jq .

# Neighborhood subgraph
curl -s "http://localhost:8000/graph/neighbors/person::eric%20ries?depth=1" | jq .

# Streaming chat
curl -sN -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"Summarize what Eric Ries says about lean startup principles.","thread_id":"t1"}'
```

### Expose the graph to other agents (MCP)

```bash
uv run python -m backend.context_graph.mcp_server
```

Point Claude Desktop, Cursor, or any MCP client at this stdio server to give them the same Context-Graph tools.

## Repo layout

```
.
├── backend/
│   ├── llm.py                       build_kimi(), build_gpt_mini(), build_embedder()
│   ├── profiles.py                  HarnessProfile registrations
│   ├── neo4j_client.py              driver + session helpers
│   ├── settings.py                  pydantic-settings + .env loader
│   ├── context_graph/
│   │   ├── api.py                   ContextGraph facade
│   │   ├── queries.py               parameterized Cypher
│   │   ├── tools.py                 @tool wrappers for PTC + MCP
│   │   └── mcp_server.py            stdio MCP exposure
│   ├── ingestion/
│   │   ├── agent.py                 create_deep_agent(gpt-5.4-mini, ...)
│   │   ├── pipeline.py              end-to-end Python pipeline per episode
│   │   ├── tools.py                 incl. ingest_one_episode super-tool
│   │   ├── extractor.py             structured-output entity/relation extraction
│   │   ├── chunker.py               tiktoken chunking
│   │   ├── embeddings.py            batched OpenAI embeddings
│   │   ├── resolver.py              alias-map canonicalization
│   │   ├── loader.py                idempotent MERGE upserts
│   │   ├── transcripts.py           RSS + Substack scrape (with disk cache)
│   │   ├── prompts.py               ingestion system prompt + PTC pattern
│   │   └── cli.py                   lennygraph-ingest entry point
│   ├── retrieval/
│   │   ├── agent.py                 create_deep_agent(kimi-k2.6, …, subagents, skills)
│   │   ├── subagents.py             researcher/critic/synthesizer specs
│   │   ├── prompts.py               retrieval system prompt + PTC patterns
│   │   └── server.py                FastAPI + SSE bridge for stream_events v3
│   └── skills/
│       ├── graph-query-style/SKILL.md
│       ├── entity-resolution/SKILL.md
│       ├── citation-format/SKILL.md
│       └── ptc-patterns/SKILL.md
├── frontend/
│   ├── package.json                 Vite + React + TS + @neo4j-nvl/react
│   ├── vite.config.ts               proxies /chat, /graph, /healthz → :8000
│   └── src/
│       ├── App.tsx                  3-pane layout
│       ├── components/{Chat,GraphCanvas,CitationPanel}.tsx
│       ├── hooks/useAgentStream.ts  SSE consumer
│       └── api/client.ts            typed REST client
├── neo4j/init.cypher                schema + constraints + vector/fulltext indexes
├── data/
│   ├── enterprise/{companies,people}.json   seed enterprise data
│   ├── transcripts/                         scraper cache (gitignored)
│   └── aliases.yaml                         curated canonical-name map
├── docker-compose.yml               Neo4j 5 community + APOC
├── pyproject.toml                   deepagents[quickjs]>=0.6, langchain-openai>=1.0, …
├── .env.example
└── README.md
```

## Configuration reference

`.env` keys:

| Key                    | Purpose                                              | Default                   |
|------------------------|------------------------------------------------------|---------------------------|
| `MOONSHOT_API_KEY`     | Retrieval agent (kimi-k2.6)                          | _required_                |
| `OPENAI_API_KEY`       | Ingestion + embeddings                               | _required_                |
| `LANGSMITH_API_KEY`    | Enables `ContextHubBackend` for the retrieval agent  | _optional_                |
| `NEO4J_URI`            | Bolt endpoint                                        | `bolt://localhost:7687`   |
| `NEO4J_USER`           |                                                      | `neo4j`                   |
| `NEO4J_PASSWORD`       | Match docker-compose                                 | `lennygraph`              |
| `NEO4J_DATABASE`       |                                                      | `neo4j`                   |
| `EMBEDDING_MODEL`      | OpenAI embeddings model                              | `text-embedding-3-small`  |
| `EMBEDDING_DIMENSIONS` | Vector size (must match Neo4j vector index)          | `1536`                    |
| `RETRIEVAL_LLM`        | Moonshot model id                                    | `kimi-k2.6`               |
| `INGESTION_LLM`        | OpenAI model id                                      | `gpt-5.4-mini`            |
| `HOST` / `PORT`        | FastAPI bind                                         | `0.0.0.0:8000`            |

## Known sharp edges

- **Substack scraping is heuristic** — falls back through `div.body` → `<article>` → `<body>`. Episodes without a public transcript return `ok: false`, and ingestion skips them.
- **First-time models or embeddings calls** cold-start latency; expect ~30-60s for the first chat turn while Kimi forms its first tool call.
- **Schema-changes are not migrations** — bumping `EMBEDDING_DIMENSIONS` requires dropping and recreating the vector indexes (or wiping the graph).
- **The QuickJS interpreter is in beta** (LangChain `LangChainBetaWarning` is expected). The retrieval prompt explicitly avoids `(async () => {})()` IIFEs because the interpreter returns a Promise handle, not its resolved value, when JS is wrapped that way.
