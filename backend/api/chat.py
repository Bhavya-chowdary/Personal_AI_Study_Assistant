import json
import sqlite3

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.database.db import get_connection, initialize_database

router = APIRouter()


class MessageCreate(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = Field(min_length=1, max_length=20000)
    sources: list[dict] = Field(default_factory=list)


class SessionCreate(BaseModel):
    title: str = Field(default="New chat", min_length=1, max_length=200)


@router.post("/chat/sessions")
def create_session(request: SessionCreate):
    initialize_database()
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO chat_sessions (title) VALUES (?)",
            (request.title,)
        )
        session_id = cursor.lastrowid
        conn.commit()
    return {"session_id": session_id, "title": request.title}


@router.get("/chat/sessions")
def list_sessions():
    initialize_database()
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT id, title, created_at, updated_at
            FROM chat_sessions
            ORDER BY updated_at DESC, id DESC
        """).fetchall()
    return {"sessions": [dict(row) for row in rows]}


@router.get("/chat/sessions/{session_id}/messages")
def get_messages(session_id: int):
    initialize_database()
    with get_connection() as conn:
        session = conn.execute(
            "SELECT id FROM chat_sessions WHERE id = ?", (session_id,)
        ).fetchone()
        if not session:
            raise HTTPException(status_code=404, detail="Chat session not found")
        rows = conn.execute("""
            SELECT id, role, content, sources_json, created_at
            FROM chat_messages
            WHERE session_id = ?
            ORDER BY id
        """, (session_id,)).fetchall()

    messages = []
    for row in rows:
        item = dict(row)
        item["sources"] = json.loads(item.pop("sources_json") or "[]")
        messages.append(item)
    return {"session_id": session_id, "messages": messages}


@router.post("/chat/sessions/{session_id}/messages")
def save_message(session_id: int, request: MessageCreate):
    initialize_database()
    with get_connection() as conn:
        session = conn.execute(
            "SELECT id FROM chat_sessions WHERE id = ?", (session_id,)
        ).fetchone()
        if not session:
            raise HTTPException(status_code=404, detail="Chat session not found")

        cursor = conn.execute("""
            INSERT INTO chat_messages (session_id, role, content, sources_json)
            VALUES (?, ?, ?, ?)
        """, (
            session_id,
            request.role,
            request.content,
            json.dumps(request.sources)
        ))
        conn.execute("""
            UPDATE chat_sessions
            SET updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (session_id,))
        conn.commit()
    return {"message_id": cursor.lastrowid, "saved": True}


@router.delete("/chat/sessions/{session_id}")
def delete_session(session_id: int):
    initialize_database()
    with get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM chat_sessions WHERE id = ?", (session_id,)
        )
        conn.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Chat session not found")
    return {"deleted": True, "session_id": session_id}
