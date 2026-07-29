# Deep Research Agent

[![README 中文](https://img.shields.io/badge/README-中文-red)](README_CN.md)

A multi-stage autonomous deep research system. Given a research question, it automatically executes the full pipeline: **Plan → Search → Browse → Extract → Report**.

## Architecture

```mermaid
flowchart LR
    Q[User Query] --> P[Planner]
    P --> L{For each<br/>sub-question}
    L --> S[Search]
    S --> B[Browse]
    B --> E[Extract]
    E --> R[Reflector]
    R -->|gaps found| L
    R -->|coverage ok| W[Reporter]
    W --> O[Markdown Report]
```

```
User Query → Planner → [Search → Browse → Extract] × N → Reflector → Reporter → Report
```

### Five Phases

| Phase | Agent | Description |
|-------|-------|-------------|
| **Plan** | `PlannerAgent` | Decomposes the query into structured sub-questions with priorities |
| **Search** | `SearcherAgent` | Retrieves relevant URLs via Tavily or Brave Search |
| **Browse** | `BrowserAgent` | Fetches page text using headless Chromium (Playwright) |
| **Extract** | `ExtractorAgent` | Pulls structured facts from page content with confidence scoring |
| **Reflect** | `ReflectorAgent` | Evaluates coverage, identifies gaps, generates follow-up questions |
| **Report** | `ReporterAgent` | Synthesizes findings into a structured Markdown report with citations |

## Quick Start

### Prerequisites

- Python ≥ 3.10
- Node.js (for frontend development; pre-built assets included)

### Setup

```bash
# Clone & enter the project
git clone <repo-url> && cd deep-research-agent

# Configure environment
cp .env.example .env
# Edit .env — add your DEEPSEEK_API_KEY and TAVILY_API_KEY

# Install dependencies
pip install -e ".[dev]"

# Install Playwright browser
playwright install chromium

# Run the server
uvicorn main:app --reload
```

Open http://localhost:8000 — the API docs are at `/docs`.

### Frontend (optional)

```bash
cd frontend
npm install
npm run dev    # Dev server at http://localhost:5173
```

A pre-built production build already exists in `frontend/dist/`. If it's missing, the backend falls back to the vanilla HTML/JS UI in `static/`.

## API

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/research` | Submit a research task |
| `GET` | `/research/{id}` | Query progress & status |
| `GET` | `/research/{id}/report` | Retrieve the completed report |
| `GET` | `/research/{id}/stream` | SSE real-time progress stream |
| `DELETE` | `/research/{id}` | Cancel a running task |
| `GET` | `/health` | Health check |

## Configuration

All settings are in `.env`:

| Variable | Description | Default |
|----------|-------------|---------|
| `DEEPSEEK_API_KEY` | DeepSeek API key | — |
| `DEEPSEEK_BASE_URL` | LLM endpoint (OpenAI-compatible) | `https://api.deepseek.com` |
| `DEEPSEEK_MODEL` | Model name | `deepseek-chat` |
| `SEARCH_PROVIDER` | `tavily` or `brave` | `tavily` |
| `TAVILY_API_KEY` | Tavily search API key | — |
| `BRAVE_API_KEY` | Brave search API key | — |
| `DEFAULT_MAX_ITERATIONS` | Max research iterations | `3` |
| `DEFAULT_MAX_SUB_QUESTIONS` | Max sub-questions per query | `5` |
| `MCP_ENABLED` | Enable MCP extensions | `false` |

## Features

- **Citation system** — Inline `[1]` `[2]` references with a full reference list and confidence scoring
- **Conflict detection** — Identifies contradictory facts and surfaces them in a "Controversial Viewpoints" section
- **Semantic deduplication** — ChromaDB-powered vector memory eliminates duplicate facts across sources
- **Reflection loop** — After each iteration, the Reflector evaluates coverage and can spawn new sub-questions
- **Credibility scoring** — Source domains are scored (`.gov` / `.edu` → 0.9, `.org` → 0.75, etc.)
- **SSE streaming** — Real-time progress updates via Server-Sent Events
- **MCP extensibility** — Modular adapters for browser, filesystem, and GitHub tools

## Tech Stack

| Layer | Technology |
|-------|------------|
| Web framework | FastAPI + Uvicorn |
| Data validation | Pydantic v2 |
| LLM | DeepSeek (OpenAI SDK compatible) |
| Search | Tavily / Brave Search |
| Browser automation | Playwright (headless Chromium) |
| Vector memory | ChromaDB + sentence-transformers |
| Frontend | Vue 3 + Vite + marked |
| MCP | Model Context Protocol SDK |

## Project Structure

```
deep-research-agent/
├── main.py              # FastAPI app entry point
├── config.py            # Pydantic settings
├── orchestrator.py      # Core pipeline orchestrator
├── agents/              # Agent implementations
│   ├── planner.py       #   Query → sub-questions
│   ├── searcher.py      #   Sub-question → URLs
│   ├── browser.py       #   URL → page text
│   ├── extractor.py     #   Text → structured facts
│   ├── reflector.py     #   Coverage analysis
│   ├── reporter.py      #   Facts → Markdown report
│   └── memory.py        #   Deduplication
├── clients/             # External service wrappers
│   ├── llm.py           #   DeepSeek API client
│   ├── search.py        #   Search provider adapter
│   ├── playwright.py    #   Browser lifecycle
│   └── chroma.py        #   Vector DB client
├── models/              # Pydantic data models
├── prompts/             # LLM prompt templates
├── mcp/                 # MCP adapters
├── api/                 # REST API routes & schemas
├── frontend/            # Vue 3 SPA
├── static/              # Vanilla HTML/JS fallback
└── tests/               # pytest test suite
```

## License

MIT
