"""自建文档元数据仓储：documents 表读写（配合自建知识库 FAISS 切片）。"""

from typing import Optional

from app.memory.db import session_scope


def add_document(
    file_name: str,
    file_path: str,
    doc_format: str,
    tags: str = "",
    source: str = "",
) -> dict:
    with session_scope() as conn:
        cur = conn.execute(
            "INSERT INTO documents (file_name, file_path, format, tags, source) VALUES (?, ?, ?, ?, ?)",
            (file_name, file_path, doc_format, tags, source),
        )
        doc_id = cur.lastrowid
        row = conn.execute(
            "SELECT id, file_name, file_path, format, tags, source, created_at FROM documents WHERE id = ?",
            (doc_id,),
        ).fetchone()
    return dict(row)


def list_documents(tag: Optional[str] = None) -> list[dict]:
    sql = "SELECT id, file_name, file_path, format, tags, source, created_at FROM documents WHERE 1=1"
    params: list = []
    if tag:
        sql += " AND tags LIKE ?"
        params.append(f"%{tag}%")
    sql += " ORDER BY id DESC"
    with session_scope() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


def get_document(doc_id: int) -> Optional[dict]:
    with session_scope() as conn:
        row = conn.execute(
            "SELECT id, file_name, file_path, format, tags, source, created_at FROM documents WHERE id = ?",
            (doc_id,),
        ).fetchone()
    return dict(row) if row else None


def delete_document(doc_id: int) -> bool:
    with session_scope() as conn:
        cur = conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        return cur.rowcount > 0
