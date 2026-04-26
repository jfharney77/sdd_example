# Spec 02 — Railway Deployment + OpenAI Provider

## Status: DRAFT
## Version: 1.0

---

## 1. Overview

Deploy the WidgetCo Support Portal to [Railway](https://railway.app) as two separate services: a FastAPI backend and a React frontend (static site). As part of this deployment, the backend gains support for **OpenAI** as an alternative LLM provider to Ollama, selectable via environment variable. Sessions remain in-memory (no persistence changes).

---

## 2. Scope

| In scope | Out of scope |
|---|---|
| OpenAI provider support alongside Ollama | Persistent sessions / database |
| Backend Railway service | Auth / user identity |
| Frontend Railway static site | Custom domains |
| Cross-service environment variable wiring | CI/CD pipelines |
| Railway config files (`railway.toml`) | Multi-region deployment |

---

## 3. LLM Provider Abstraction

### 3.1 Provider Selection

A new env var `LLM_PROVIDER` selects the active provider:

| Value | Description |
|---|---|
| `ollama` | Use Ollama (default, preserves existing behavior) |
| `openai` | Use OpenAI API |

`backend/config/model.py` is the single source of truth for all model configuration. It must be extended to support both providers.

### 3.2 Updated `config/model.py`

```python
# Provider
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama")   # "ollama" | "openai"

# Ollama (existing)
OLLAMA_MODEL    = os.getenv("OLLAMA_MODEL", "llama3")
OLLAMA_BASE_URL = _resolve_ollama_base_url()           # existing WSL logic unchanged
OLLAMA_TIMEOUT  = int(os.getenv("OLLAMA_TIMEOUT", "120"))

# OpenAI
OPENAI_MODEL    = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
OPENAI_API_KEY  = os.getenv("OPENAI_API_KEY", "")
```

### 3.3 Agent Changes (`agent/graph.py`)

The `llm_call` node must instantiate the correct LLM based on `LLM_PROVIDER`:

- `ollama` → `langchain_ollama.OllamaLLM` (existing)
- `openai` → `langchain_openai.ChatOpenAI`

The rest of the graph (`inject_context`, `parse_directive`) is unchanged.

New dependency to add to `requirements.txt`: `langchain-openai`.

### 3.4 Startup Validation

On startup, `main.py` must validate the provider config and fail fast with a clear error if required variables are missing:

- If `LLM_PROVIDER=openai` and `OPENAI_API_KEY` is empty → raise `RuntimeError` with a descriptive message.
- If `LLM_PROVIDER=ollama` → no additional validation (existing behavior).

---

## 4. Railway Deployment

### 4.1 Architecture

```
Railway Project: widgetco-support
│
├── Service: backend   (Python / FastAPI)
│   └── https://backend-<hash>.railway.app
│
└── Service: frontend  (Node / Vite static)
    └── https://frontend-<hash>.railway.app
```

The frontend calls the backend via `VITE_API_BASE_URL`. The backend allows the frontend origin via `ALLOWED_ORIGINS`.

### 4.2 Backend Railway Config

File: **`backend/railway.toml`**

```toml
[build]
builder = "nixpacks"

[deploy]
startCommand = "uvicorn main:app --host 0.0.0.0 --port $PORT"
healthcheckPath = "/health"
healthcheckTimeout = 30
restartPolicyType = "on_failure"
```

Railway injects `$PORT` automatically — uvicorn must bind to it.

**Backend env vars (set in Railway dashboard):**

| Variable | Required | Description |
|---|---|---|
| `LLM_PROVIDER` | yes | `openai` (on Railway) |
| `OPENAI_API_KEY` | yes (if openai) | OpenAI secret key |
| `OPENAI_MODEL` | no | Defaults to `gpt-4o-mini` |
| `ALLOWED_ORIGINS` | yes | Frontend Railway URL (e.g. `https://frontend-xyz.railway.app`) |

### 4.3 Frontend Railway Config

File: **`frontend/railway.toml`**

```toml
[build]
builder = "nixpacks"
buildCommand = "npm install && npm run build"

[deploy]
startCommand = "npx serve dist --listen $PORT"
```

**Frontend env vars (set in Railway dashboard):**

| Variable | Required | Description |
|---|---|---|
| `VITE_API_BASE_URL` | yes | Backend Railway URL (e.g. `https://backend-xyz.railway.app`) |

### 4.4 Frontend API Base URL

Currently `frontend/src/api/chatApi.js` uses a hardcoded relative base path (`/api/v1`). This works when frontend and backend share an origin, but breaks when they are on separate Railway domains.

**Change required in `chatApi.js`:**

```js
const BASE = (import.meta.env.VITE_API_BASE_URL ?? '') + '/api/v1'
```

- In development (no env var set) this resolves to `/api/v1` — existing behavior preserved.
- On Railway, `VITE_API_BASE_URL` is set to the backend service URL and the full URL is used.

### 4.5 Health Check Endpoint

The backend must expose a `/health` endpoint (referenced in `railway.toml`) so Railway can verify the service is up:

```
GET /health → 200 {"status": "ok"}
```

Add directly to `main.py`.

---

## 5. Local Development Compatibility

All changes must be backwards-compatible with local development:

- `LLM_PROVIDER` defaults to `ollama` — no change needed for local dev.
- `VITE_API_BASE_URL` is unset locally — relative `/api/v1` path used as before.
- `backend/.env.example` must be updated to document the new variables.

---

## 6. Acceptance Criteria

- [ ] `LLM_PROVIDER=openai` routes agent calls through OpenAI; `LLM_PROVIDER=ollama` preserves existing Ollama behavior.
- [ ] Starting the backend with `LLM_PROVIDER=openai` and no `OPENAI_API_KEY` fails immediately with a clear error message.
- [ ] `GET /health` returns `200 {"status": "ok"}`.
- [ ] Frontend reads `VITE_API_BASE_URL` at build time; falls back to relative path when unset.
- [ ] Backend and frontend deploy successfully as separate Railway services.
- [ ] A chat message sent from the deployed frontend receives a reply from the deployed backend via OpenAI.
- [ ] Local development with Ollama continues to work without any `.env` changes.
