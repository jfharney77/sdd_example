# Spec 01 — Base Site: Cobrowsing Chat + Content Interface

## Status: DELIVERED
## Version: 1.2

---

## 1. Overview

A single-page web application that serves as the customer support portal for **WidgetCo**, a fictional company that sells widgets. The site simulates a cobrowsing support experience: a customer can chat with a support agent while simultaneously viewing relevant support content (product pages, FAQs, troubleshooting guides) in the same window.

The UI presents a content area alongside a persistent chat panel. An AI agent (LangGraph + Ollama/qwen2.5) plays the role of a WidgetCo support agent. The key behavior is **bidirectional coupling**: the agent's responses can modify what is rendered in the content area (e.g. surfacing a relevant FAQ or product page), and interactions in the content area can inject context into the agent's conversation (e.g. clicking a product the customer is asking about).

This spec covers the base site only. Authentication, persistent content types, and multi-user sessions are deferred to subsequent specs.

---

## 2. Architecture

```
┌─────────────────────────────────────────────────────┐
│                    Browser (SPA)                    │
│                                                     │
│  ┌──────────────────────┐  ┌─────────────────────┐  │
│  │    Content Panel     │  │     Chat Panel      │  │
│  │   (center/main)      │  │     (right side)    │  │
│  └──────────┬───────────┘  └──────────┬──────────┘  │
│             │  content events          │ chat events  │
│             └──────────┬──────────────┘              │
└────────────────────────┼────────────────────────────┘
                         │ REST HTTP
          ┌──────────────▼──────────────┐
          │        FastAPI Server        │
          │                             │
          │   POST /chat/message        │
          │   GET  /chat/history/{id}   │
          │   POST /chat/session        │
          │   DELETE /chat/session/{id} │
          └──────────────┬──────────────┘
                         │
          ┌──────────────▼──────────────┐
          │      LangGraph Agent        │
          │   (Ollama / qwen2.5 LLM)    │
          │   - Conversation state      │
          │   - Content directive tool  │
          └─────────────────────────────┘
```

**Tech Stack:**
- Frontend: React (Vite), plain CSS or Tailwind
- Backend: Python, FastAPI, LangGraph, Ollama (local qwen2.5)
- Transport: REST JSON over HTTP (polling or SSE for streaming — see §5.3)

---

## 3. Frontend Specification

### 3.1 Layout

```
┌──────────────────────────────────────────────────┐
│  [App Header — title, minimal nav]               │
├──────────────────────────┬───────────────────────┤
│                          │                       │
│     Content Panel        │     Chat Panel        │
│     (flex-grow)          │     (fixed ~380px)    │
│                          │                       │
│                          │  ┌─────────────────┐  │
│                          │  │  Message list   │  │
│                          │  │  (scrollable)   │  │
│                          │  └─────────────────┘  │
│                          │  ┌─────────────────┐  │
│                          │  │  [Input] [Send] │  │
│                          │  └─────────────────┘  │
└──────────────────────────┴───────────────────────┘
```

- The layout is a horizontal flex row beneath the header.
- Content panel takes remaining width; chat panel has a fixed width (~380px, responsive min ~300px).
- Both panels are full viewport height minus the header.

### 3.2 Chat Panel

**Message List**
- Displays messages in chronological order, newest at the bottom.
- Each message shows: role badge (`user` / `assistant`), message text, timestamp.
- Auto-scrolls to the latest message on new content.
- Renders Markdown in assistant messages (bold, lists, code blocks).

**Input Area**
- Textarea (auto-grows up to ~4 lines) with a Send button.
- Submit on `Enter` (Shift+Enter for newline), or clicking Send.
- Disabled while a response is pending; shows a loading indicator on the Send button.
- Clears input after submission.

### 3.3 Content Panel

- Default state: displays a placeholder message ("Welcome to WidgetCo Support. How can we help you today?").
- Content is driven by `ContentDirective` objects returned in agent responses (§4.3).
- Supported initial content types:
  - `markdown` — render a Markdown document (e.g. a FAQ article or troubleshooting guide)
  - `html` — render a sanitized HTML snippet (e.g. a product detail card)
  - `message` — render a plain text/info message (e.g. a status update or confirmation)
- Content transitions: fade-in on update.
- Content interactions that feed back to chat (§3.4).

### 3.4 Bidirectional Coupling

**Chat → Content:** When the agent response includes a `content_directive` field, the frontend updates the Content Panel to render that directive.

**Content → Chat:** User interactions within the Content Panel can emit "context events" that are prepended as system context to the next user message. Initial event types:
- `element_clicked` — user clicked a link or button in rendered content (sends element text/href as context)
- `manual_inject` — a visible "Send to chat" button on the content panel sends the current content summary as context

These context injections are invisible to the user in the chat message list (they are prepended silently to the outgoing payload, not rendered as a message bubble).

---

## 4. Backend Specification

### 4.1 API — Endpoints

All endpoints are under `/api/v1`. Request/response bodies are JSON. Errors follow `{"detail": "..."}` (FastAPI default).

---

#### `POST /api/v1/chat/session`

Create a new chat session. Returns a session ID used in subsequent calls.

**Response `201`:**
```json
{
  "session_id": "uuid-string",
  "created_at": "2026-04-25T12:00:00Z"
}
```

---

#### `DELETE /api/v1/chat/session/{session_id}`

Destroy a session and its in-memory state.

**Response `204`:** No content.

---

#### `POST /api/v1/chat/message`

Send a user message and receive the agent's response.

**Request body:**
```json
{
  "session_id": "uuid-string",
  "message": "string — user-visible message text",
  "context": "string | null — optional injected context (from content events)"
}
```

**Response `200`:**
```json
{
  "message_id": "uuid-string",
  "role": "assistant",
  "content": "string — assistant reply text",
  "content_directive": {
    "type": "markdown | html | message | null",
    "payload": "string"
  } | null,
  "created_at": "2026-04-25T12:00:01Z"
}
```

If `content_directive` is non-null, the frontend must update the Content Panel.

---

#### `GET /api/v1/chat/history/{session_id}`

Retrieve the full message history for a session.

**Response `200`:**
```json
{
  "session_id": "uuid-string",
  "messages": [
    {
      "message_id": "uuid-string",
      "role": "user | assistant",
      "content": "string",
      "content_directive": { ... } | null,
      "created_at": "ISO8601"
    }
  ]
}
```

---

### 4.2 LangGraph Agent

The agent is implemented as a LangGraph `StateGraph` with the following nodes:

```
[input] → [inject_context] → [llm_call] → [parse_directive] → [output]
```

- **inject_context**: Merges `context` from the request into the message before passing to the LLM (as a system-role prefix, not shown in history).
- **llm_call**: Calls Ollama with qwen2.5 via LangChain's `OllamaLLM`. Model name and base URL are loaded from `backend/config/model.py` (see §4.4). Conversation history is passed as the full message list.
- **parse_directive**: Post-processes the LLM output to extract any `<content_directive>` block (see §4.3). Strips the directive from the user-facing text.

Agent state per session is stored in-process (Python dict keyed by `session_id`). No persistence in this spec.

### 4.3 Content Directive Protocol

The agent can embed a structured directive in its response using an XML-style tag that the parse step extracts before returning text to the user:

```
<content_directive type="markdown">
# Hello World
This content will render in the content panel.
</content_directive>
```

The system prompt instructs the agent: "You are a helpful support agent for WidgetCo, a company that sells widgets. Help customers with product questions, troubleshooting, orders, and returns. When you want to display a relevant article, product detail, or guide in the customer's content panel, include a `<content_directive type='...'>` block. Do not explain this mechanism to the user."

The `parse_directive` node strips this block from `content` and populates `content_directive` in the response.

### 4.4 CORS & Configuration

- CORS: allow `http://localhost:5173` (Vite dev) in development. Configurable via env var `ALLOWED_ORIGINS`.

#### Model Configuration File

All model parameters are declared in a single file: **`backend/config/model.py`**. This is the only place that needs to change when swapping models.

```python
# backend/config/model.py
OLLAMA_MODEL    = "qwen2.5"           # swap this to change the model
OLLAMA_BASE_URL = "..."               # resolved at runtime (see WSL note below)
OLLAMA_TIMEOUT  = 120                 # seconds
```

`OLLAMA_MODEL` and `OLLAMA_BASE_URL` can be overridden by env vars of the same name (env vars take precedence over the file). This lets the file serve as the documented default while still allowing runtime overrides via `.env`.

#### Ollama on Windows / WSL

Ollama runs on the **Windows host**, not inside WSL. When the FastAPI server is running inside WSL, `localhost` resolves to the WSL instance, not Windows — so the default `http://localhost:11434` will fail.

**Resolution at startup:** `backend/config/model.py` must detect whether it is running inside WSL and set `OLLAMA_BASE_URL` accordingly:

1. Check for WSL by testing if `/proc/version` contains `microsoft` (case-insensitive).
2. If WSL is detected and `OLLAMA_BASE_URL` is not set via env var, resolve the Windows host IP from `/etc/resolv.conf` (the `nameserver` line) and use `http://<windows-host-ip>:11434`.
3. If not WSL (or env var is set), use `http://localhost:11434`.

This logic lives entirely in `backend/config/model.py` so the rest of the codebase simply imports `OLLAMA_BASE_URL` without needing to know about the WSL detail.

---

## 5. Non-Functional Requirements

### 5.1 Session Lifecycle
- Sessions are in-memory only. Restarting the server loses all sessions.
- Frontend generates a session on first load and persists the `session_id` in `sessionStorage`.

### 5.2 Error Handling
- If the agent call fails, the API returns `503` with `{"detail": "Agent unavailable"}`.
- The frontend shows an inline error in the chat ("Something went wrong, please try again.") without crashing.
- If the session ID is unknown, the API returns `404`. The frontend re-creates the session.

### 5.3 Streaming (deferred)
- This spec uses request/response (blocking). Streaming via SSE is noted as a future enhancement.
- The loading indicator in the chat input covers the blocking wait.

### 5.4 Content Sanitization
- `html` directives must be sanitized before rendering (e.g., DOMPurify) to prevent XSS.

---

## 6. Out of Scope (future specs)

- User authentication / identity
- Persistent sessions (database-backed)
- Multiple concurrent users / multi-tenancy
- Streaming LLM responses (SSE)
- Rich content types (tables, charts, forms)
- File/image upload in chat
- Content Panel navigation history

---

## 7. Acceptance Criteria

- [x] User can open the app and see the two-panel layout.
- [x] User can type a message and receive a reply from qwen2.5 via the FastAPI agent.
- [x] Agent response containing a `content_directive` updates the Content Panel.
- [x] Clicking an element in the Content Panel injects context into the next chat message.
- [x] Session persists across page refreshes (within the same browser tab session).
- [x] Refreshing the page reloads chat history for the existing session.
- [x] API returns appropriate errors for unknown sessions and agent failures.
