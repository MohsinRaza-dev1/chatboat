import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, ChatSession
from app.auth import get_current_user
from app.schemas import (
    ChatRequest,
    ChatResponse,
    SessionListResponse,
    SessionMessagesResponse,
    NewSessionResponse,
    DeleteSessionRequest,
)
from app.chat_engine import chat_engine

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("/send", response_model=ChatResponse)
def send_message(payload: ChatRequest, current_user: User = Depends(get_current_user)):
    session_id = payload.session_id or str(uuid.uuid4())
    chat_engine.create_session(current_user.id, session_id)
    response = chat_engine.chat(payload.message, session_id, current_user.id)
    return ChatResponse(response=response, session_id=session_id)


@router.post("/clear")
def clear_session(payload: ChatRequest, current_user: User = Depends(get_current_user)):
    chat_engine.clear_session(payload.session_id)
    return {"detail": "Session cleared"}


@router.get("/new-session", response_model=NewSessionResponse)
def new_session(current_user: User = Depends(get_current_user)):
    return {"session_id": str(uuid.uuid4())}


@router.get("/sessions", response_model=SessionListResponse)
def list_sessions(current_user: User = Depends(get_current_user)):
    sessions = chat_engine.get_sessions_for_user(current_user.id)
    return {"sessions": sessions}


@router.get("/history/{session_id}", response_model=SessionMessagesResponse)
def get_history(session_id: str, current_user: User = Depends(get_current_user)):
    messages = chat_engine.get_session_messages(session_id)
    return {"session_id": session_id, "messages": messages}


@router.delete("/session/{session_id}")
def delete_session(session_id: str, current_user: User = Depends(get_current_user)):
    success = chat_engine.delete_session(session_id, current_user.id)
    if not success:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"detail": "Session deleted"}
