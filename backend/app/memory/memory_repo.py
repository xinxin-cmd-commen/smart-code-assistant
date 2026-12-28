"""长期记忆仓储：long_term_memory 表读写（preference / fact）。"""

from typing import Optional

from app.memory.db import session_scope

VALID_TYPES = ("preference", "fact")


def add_memory(memory_type: str, content: str, tags: str = "", source: str = "") -> dict:
    if memory_type not in VALID_TYPES:
        raise ValueError(f"非法记忆类型: {memory_type}")
    content = content.strip()
    with session_scope() as conn:
        # 同类型且内容完全一致的记忆视为重复，直接返回已有记录，避免上下文被重复污染
        existing = conn.execute(
            "SELECT id, type, content, tags, source, created_at FROM long_term_memory "
            "WHERE type = ? AND content = ?",
            (memory_type, content),
        ).fetchone()
        if existing is not None:
            return dict(existing)
        cur = conn.execute(
            "INSERT INTO long_term_memory (type, content, tags, source) VALUES (?, ?, ?, ?)",
            (memory_type, content, tags, source),
        )
        memory_id = cur.lastrowid
        row = conn.execute(
            "SELECT id, type, content, tags, source, created_at FROM long_term_memory WHERE id = ?",
            (memory_id,),
        ).fetchone()
    return dict(row)


def list_memory(memory_type: Optional[str] = None, tag: Optional[str] = None) -> list[dict]:
    sql = "SELECT id, type, content, tags, source, created_at FROM long_term_memory WHERE 1=1"
    params: list = []
    if memory_type:
        sql += " AND type = ?"
        params.append(memory_type)
    if tag:
        sql += " AND tags LIKE ?"
        params.append(f"%{tag}%")
    sql += " ORDER BY id DESC"
    with session_scope() as conn:
        rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]


def search_memory(keyword: Optional[str] = None, memory_type: Optional[str] = None) -> list[dict]:
    """关键词模糊匹配；语义检索在 RAG 阶段接入向量库后替换。"""
    sql = "SELECT id, type, content, tags, source, created_at FROM long_term_memory WHERE 1=1"
    params: list = []
    if memory_type:
        sql += " AND type = ?"
        params.append(memory_type)
    if keyword:
        sql += " AND (content LIKE ? OR tags LIKE ?)"
        params.extend([f"%{keyword}%", f"%{keyword}%"])
    sql += " ORDER BY id DESC"
    with session_scope() as conn:
        rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]


def delete_memory(memory_id: int) -> bool:
    with session_scope() as conn:
        cur = conn.execute("DELETE FROM long_term_memory WHERE id = ?", (memory_id,))
        return cur.rowcount > 0
