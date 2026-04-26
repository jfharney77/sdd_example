# WidgetCo Support Portal

A cobrowsing customer support simulation built with React, FastAPI, and LangGraph. This project is an example of **spec-driven development (SDD)** — each feature is defined in a spec before implementation, and the spec's acceptance criteria determine when the feature is done.

## What it does

The app simulates a customer support experience with two panels side by side:

- **Content Panel** (center) — displays support articles, product guides, and other content pushed by the AI agent
- **Chat Panel** (right) — a conversation with an AI support agent powered by a local LLM via Ollama

The defining feature is **bidirectional coupling**:
- The agent can push content directives to the content panel mid-conversation (e.g. surfacing a relevant FAQ article)
- Clicking elements in the content panel silently injects context into the next chat message (e.g. "user clicked the Widget Pro 3000 troubleshooting guide")

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React (Vite) |
| Backend | Python, FastAPI |
| Agent | LangGraph, LangChain |
| LLM | Ollama (llama3 / qwen2.5) |
| Transport | REST JSON |

## Architecture

```
┌──────────────────────────────────────────────────┐
│                  Browser (SPA)                   │
│  ┌─────────────────────┐  ┌────────────────────┐ │
│  │   Content Panel     │  │    Chat Panel      │ │
│  │  (agent-driven)     │◄─►  (user + agent)   │ │
│  └─────────────────────┘  └────────────────────┘ │
└───────────────────┬──────────────────────────────┘
                    │ REST HTTP
        ┌───────────▼───────────┐
        │      FastAPI          │
        │  /api/v1/chat/*       │
        └───────────┬───────────┘
                    │
        ┌───────────▼───────────┐
        │   LangGraph Agent     │
        │  inject_context       │
        │  → llm_call           │
        │  → parse_directive    │
        └───────────────────────┘
```

The agent uses a three-node LangGraph pipeline:
1. **inject_context** — prepends any content panel interactions to the user message
2. **llm_call** — calls Ollama with the full conversation history
3. **parse_directive** — extracts `<content_directive>` XML blocks from the LLM output and strips them from the user-facing reply

## Getting started

### Prerequisites

- Python 3.11+
- Node.js 18+
- [Ollama](https://ollama.com) running with `llama3` pulled (`ollama pull llama3`)

> **WSL users:** Ollama must run on the Windows host with `OLLAMA_HOST=0.0.0.0 ollama serve`. The backend auto-detects WSL and resolves the Windows host IP.

### Running the app

```bash
# Start everything
bash scripts/start_all.sh

# Or start separately
bash scripts/start_backend.sh   # http://localhost:8000
bash scripts/start_frontend.sh  # http://localhost:5173

# Stop everything
bash scripts/stop_all.sh
```

### Backend config

```bash
cd backend
cp .env.example .env   # then edit as needed
```

Key env vars:

| Variable | Default | Description |
|---|---|---|
| `OLLAMA_MODEL` | `llama3` | Model name passed to Ollama |
| `OLLAMA_BASE_URL` | auto-detected | Ollama API base URL |
| `ALLOWED_ORIGINS` | `http://localhost:5173` | CORS allowed origins |

## Spec-driven development

All features are defined in `specs/` before implementation. Each spec includes an overview, architecture notes, API contracts, and a checklist of acceptance criteria. A spec moves from `DRAFT` → `DELIVERED` once all criteria are verified manually.

| Spec | Status | Description |
|---|---|---|
| `spec_01_base.md` | DELIVERED | Base layout, chat/content coupling, LangGraph agent, session management |

## API

All endpoints are under `/api/v1`.

| Method | Path | Description |
|---|---|---|
| `POST` | `/chat/session` | Create a new session |
| `DELETE` | `/chat/session/{id}` | End a session |
| `POST` | `/chat/message` | Send a message, get agent reply + optional content directive |
| `GET` | `/chat/history/{id}` | Retrieve full message history |

## Project structure

```
├── backend/
│   ├── agent/          # LangGraph graph and session state
│   ├── api/routes/     # FastAPI route handlers
│   ├── config/         # Model config and WSL detection
│   ├── models/         # Pydantic request/response models
│   └── main.py
├── frontend/
│   └── src/
│       ├── components/ # ChatPanel, ContentPanel
│       ├── hooks/      # useChat (session lifecycle, API calls)
│       └── api/        # chatApi fetch wrapper
├── scripts/            # start/stop shell scripts
└── specs/              # Spec documents
```
