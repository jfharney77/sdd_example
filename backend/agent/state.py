from typing import TypedDict
from datetime import datetime, timezone

# In-memory store: session_id -> session dict
_sessions: dict[str, dict] = {}


def create_session(session_id: str) -> dict:
    session = {
        "session_id": session_id,
        "messages": [],  # list of {role, content, message_id, created_at}
        "created_at": datetime.now(timezone.utc),
    }
    _sessions[session_id] = session
    return session


def get_session(session_id: str) -> dict | None:
    return _sessions.get(session_id)


def delete_session(session_id: str) -> bool:
    return _sessions.pop(session_id, None) is not None


def append_message(session_id: str, message: dict) -> None:
    _sessions[session_id]["messages"].append(message)
