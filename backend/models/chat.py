from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ContentDirective(BaseModel):
    type: str  # "markdown" | "html" | "message"
    payload: str


class MessageRequest(BaseModel):
    session_id: str
    message: str
    context: Optional[str] = None


class MessageResponse(BaseModel):
    message_id: str
    role: str
    content: str
    content_directive: Optional[ContentDirective] = None
    created_at: datetime


class SessionResponse(BaseModel):
    session_id: str
    created_at: datetime


class HistoryMessage(BaseModel):
    message_id: str
    role: str
    content: str
    content_directive: Optional[ContentDirective] = None
    created_at: datetime


class HistoryResponse(BaseModel):
    session_id: str
    messages: list[HistoryMessage]
