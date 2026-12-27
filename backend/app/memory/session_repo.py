"""会话与短期历史仓储：sessions / messages 表读写。"""

import uuid
from typing import Optional

from app.memory.db import session_scope


def _new_id() -> str:
    return uuid.uuid4().hex


def create_session(title: str = "新会话") -> dict:
    sid = _new_id()
    with session_scope() as conn:
        conn.execute(
            "INSERT INTO sessions (id, title) VALUES (?, ?)",
            (sid, title),
        )
    return get_session(sid)


def get_session(session_id: str) -> Optional[dict]:
    with session_scope() as conn:
        row = conn.execute(
            "SELECT id, title, created_at, updated_at FROM sessions WHERE id = ?",
            (session_id,),
        ).fetchone()
        return dict(row) if row else None


def list_sessions() -> list[dict]:
    with session_scope() as conn:
        rows = conn.execute(
            """
            SELECT s.id, s.title, s.created_at, s.updated_at,
                   (SELECT COUNT(*) FROM messages m WHERE m.session_id = s.id) AS message_count
            FROM sessions s
            ORDER BY s.updated_at DESC
            """
        ).fetchall()
        return [dict(r) for r in rows]


def rename_session(session_id: str, title: str) -> Optional[dict]:
    with session_scope() as conn:
        cur = conn.execute(
            "UPDATE sessions SET title = ?, updated_at = datetime('now', 'localtime') WHERE id = ?",
            (title, session_id),
        )
        if cur.rowcount == 0:
            return None
    return get_session(session_id)


def delete_session(session_id: str) -> bool:
    with session_scope() as conn:
        cur = conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
        return cur.rowcount > 0


def touch_session(session_id: str) -> None:
    with session_scope() as conn:
        conn.execute(
            "UPDATE sessions SET updated_at = datetime('now', 'localtime') WHERE id = ?",
            (session_id,),
        )


def add_message(session_id: str, role: str, content: str) -> dict:
    with session_scope() as conn:
        cur = conn.execute(
            "INSERT INTO messages (session_id, role, content) VALUES (?, ?, ?)",
            (session_id, role, content),
        )
        msg_id = cur.lastrowid
        row = conn.execute(
            "SELECT id, session_id, role, content, created_at FROM messages WHERE id = ?",
            (msg_id,),
        ).fetchone()
    touch_session(session_id)
    return dict(row)


def list_messages(session_id: str, limit: Optional[int] = None) -> list[dict]:
    with session_scope() as conn:
        if limit is not None:
            rows = conn.execute(
                "SELECT id, session_id, role, content, created_at FROM messages "
                "WHERE session_id = ? ORDER BY id DESC LIMIT ?",
                (session_id, limit),
            ).fetchall()
            rows = list(reversed(rows))
        else:
            rows = conn.execute(
                "SELECT id, session_id, role, content, created_at FROM messages "
                "WHERE session_id = ? ORDER BY id ASC",
                (session_id,),
            ).fetchall()
        return [dict(r) for r in rows]
