import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException
from models.chat import (
    MessageRequest, MessageResponse, SessionResponse,
    HistoryResponse, HistoryMessage, ContentDirective,
)
from agent.state import create_session, get_session, delete_session, append_message
from agent.graph import agent

router = APIRouter()


@router.post("/chat/session", response_model=SessionResponse, status_code=201)
def new_session():
    session_id = str(uuid.uuid4())
    session = create_session(session_id)
    return SessionResponse(session_id=session_id, created_at=session["created_at"])


@router.delete("/chat/session/{session_id}", status_code=204)
def end_session(session_id: str):
    if not delete_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found")


@router.post("/chat/message", response_model=MessageResponse)
def send_message(body: MessageRequest):
    session = get_session(body.session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    user_msg = {"role": "user", "content": body.message}
    append_message(body.session_id, {
        **user_msg,
        "message_id": str(uuid.uuid4()),
        "created_at": datetime.now(timezone.utc),
        "content_directive": None,
    })

    try:
        result = agent.invoke({
            "messages": [{"role": m["role"], "content": m["content"]} for m in session["messages"]],
            "context": body.context,
            "reply": "",
            "content_directive": None,
        })
    except Exception:
        raise HTTPException(status_code=503, detail="Agent unavailable")

    directive = None
    if result["content_directive"]:
        directive = ContentDirective(**result["content_directive"])

    now = datetime.now(timezone.utc)
    message_id = str(uuid.uuid4())
    append_message(body.session_id, {
        "role": "assistant",
        "content": result["reply"],
        "message_id": message_id,
        "created_at": now,
        "content_directive": result["content_directive"],
    })

    return MessageResponse(
        message_id=message_id,
        role="assistant",
        content=result["reply"],
        content_directive=directive,
        created_at=now,
    )


@router.get("/chat/history/{session_id}", response_model=HistoryResponse)
def get_history(session_id: str):
    session = get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    messages = [
        HistoryMessage(
            message_id=m["message_id"],
            role=m["role"],
            content=m["content"],
            content_directive=ContentDirective(**m["content_directive"]) if m.get("content_directive") else None,
            created_at=m["created_at"],
        )
        for m in session["messages"]
    ]
    return HistoryResponse(session_id=session_id, messages=messages)
