# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

WidgetCo Support Portal — a cobrowsing customer support simulation. A React SPA with a chat panel (right) and a content panel (center/main). An AI support agent (LangGraph + Ollama/llama3) powers the chat via a FastAPI REST backend. The defining feature is bidirectional coupling: agent responses can push `content_directive` payloads to the content panel, and content panel interactions inject silent context into the next chat message.

## Specs

All specs live in `specs/`. Always consult the relevant spec before implementing a feature.

- `specs/spec_01_base.md` — base site: layout, API contract, agent design, content directive protocol

## Commands

### Backend
```bash
cd backend
pip install -r requirements.txt
cp .env.example .env          # then set values
uvicorn main:app --reload     # http://localhost:8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev                   # http://localhost:5173
```

## Architecture

### Backend (`backend/`)
- `main.py` — FastAPI app, CORS config, router registration
- `config/model.py` — single source of truth for `OLLAMA_MODEL`, `OLLAMA_BASE_URL`, `OLLAMA_TIMEOUT`; auto-detects WSL and resolves the Windows host IP so Ollama is reachable from WSL
- `api/routes/chat.py` — all `/api/v1/chat/` endpoints
- `agent/graph.py` — LangGraph `StateGraph` (inject_context → llm_call → parse_directive)
- `agent/state.py` — in-memory session store (dict keyed by `session_id`)
- `models/chat.py` — Pydantic request/response models

### Frontend (`frontend/src/`)
- `App.jsx` — root layout: header + two-panel flex row
- `components/ChatPanel/` — message list, input area, loading state
- `components/ContentPanel/` — renders content directives (`markdown`, `html`, `message`)
- `hooks/useChat.js` — chat state, session lifecycle, API calls
- `api/chatApi.js` — fetch wrapper for all backend calls

### Content Directive Protocol
The agent embeds `<content_directive type="...">...</content_directive>` in its LLM output. The backend `parse_directive` node strips it from the user-facing reply and returns it as `content_directive: {type, payload}` in the API response. The frontend reads this field and updates ContentPanel on every response.

### Session Management
Sessions are in-memory only on the server. The frontend persists `session_id` in `sessionStorage`. On a 404 from the server, the frontend re-creates the session automatically.
