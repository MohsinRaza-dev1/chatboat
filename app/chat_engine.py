from datetime import datetime
from typing import Dict, List

from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_groq import ChatGroq
from sqlalchemy.orm import Session

from app.config import GROQ_API_KEY, GROQ_MODEL, GROQ_TEMPERATURE, GROQ_MAX_TOKENS
from app.models import ChatSession, ChatMessage
from app.database import SessionLocal


class ChatEngine:
    def __init__(self):
        llm = ChatGroq(
            model=GROQ_MODEL,
            temperature=GROQ_TEMPERATURE,
            max_tokens=GROQ_MAX_TOKENS,
            api_key=GROQ_API_KEY,
        )

        prompt = ChatPromptTemplate.from_messages([
            ("system", "You are a helpful, friendly AI assistant. Answer clearly and concisely."),
            MessagesPlaceholder(variable_name="history"),
            ("human", "{user_input}"),
        ])

        parser = StrOutputParser()

        self._store: Dict[str, InMemoryChatMessageHistory] = {}

        self._chain = RunnableWithMessageHistory(
            prompt | llm | parser,
            self._get_session_history,
            input_messages_key="user_input",
            history_messages_key="history",
        )

    def _get_session_history(self, session_id: str) -> InMemoryChatMessageHistory:
        if session_id not in self._store:
            db = SessionLocal()
            try:
                self._store[session_id] = InMemoryChatMessageHistory()
                db_session = db.query(ChatSession).filter(ChatSession.session_id == session_id).first()
                if db_session:
                    for msg in db_session.messages:
                        if msg.role == "human":
                            self._store[session_id].add_user_message(msg.content)
                        elif msg.role == "ai":
                            self._store[session_id].add_ai_message(msg.content)
            finally:
                db.close()
        return self._store[session_id]

    def _persist_message(self, session_id: str, role: str, content: str, user_id: int):
        db = SessionLocal()
        try:
            db_session = db.query(ChatSession).filter(ChatSession.session_id == session_id).first()
            if not db_session:
                return
            msg = ChatMessage(session_id=db_session.id, role=role, content=content)
            db.add(msg)
            db_session.updated_at = datetime.utcnow()
            db.commit()
        finally:
            db.close()

    def chat(self, message: str, session_id: str, user_id: int) -> str:
        self._persist_message(session_id, "human", message, user_id)
        response = self._chain.invoke(
            {"user_input": message},
            config={"configurable": {"session_id": session_id}},
        )
        self._persist_message(session_id, "ai", response, user_id)
        return response

    def clear_session(self, session_id: str) -> None:
        self._store.pop(session_id, None)
        db = SessionLocal()
        try:
            db_session = db.query(ChatSession).filter(ChatSession.session_id == session_id).first()
            if db_session:
                db.query(ChatMessage).filter(ChatMessage.session_id == db_session.id).delete()
                db.commit()
        finally:
            db.close()

    def get_sessions_for_user(self, user_id: int) -> List[dict]:
        db = SessionLocal()
        try:
            sessions = (
                db.query(ChatSession)
                .filter(ChatSession.user_id == user_id)
                .order_by(ChatSession.updated_at.desc())
                .all()
            )
            return [
                {
                    "session_id": s.session_id,
                    "title": s.title,
                    "created_at": s.created_at.isoformat(),
                    "updated_at": s.updated_at.isoformat(),
                }
                for s in sessions
            ]
        finally:
            db.close()

    def get_session_messages(self, session_id: str) -> List[dict]:
        db = SessionLocal()
        try:
            db_session = db.query(ChatSession).filter(ChatSession.session_id == session_id).first()
            if not db_session:
                return []
            return [
                {"role": msg.role, "content": msg.content, "created_at": msg.created_at.isoformat()}
                for msg in db_session.messages
            ]
        finally:
            db.close()

    def create_session(self, user_id: int, session_id: str) -> None:
        db = SessionLocal()
        try:
            existing = db.query(ChatSession).filter(ChatSession.session_id == session_id).first()
            if not existing:
                db_session = ChatSession(session_id=session_id, user_id=user_id)
                db.add(db_session)
                db.commit()
        finally:
            db.close()

    def delete_session(self, session_id: str, user_id: int) -> bool:
        db = SessionLocal()
        try:
            db_session = db.query(ChatSession).filter(
                ChatSession.session_id == session_id,
                ChatSession.user_id == user_id,
            ).first()
            if not db_session:
                return False
            db.delete(db_session)
            db.commit()
            self._store.pop(session_id, None)
            return True
        finally:
            db.close()


chat_engine = None


def get_chat_engine():
    global chat_engine
    if chat_engine is None:
        chat_engine = ChatEngine()
    return chat_engine
