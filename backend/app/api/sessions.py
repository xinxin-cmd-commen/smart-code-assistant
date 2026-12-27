"""会话管理接口：创建、列表、详情、重命名、删除，以及短期历史读取。"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.memory import memory_service

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


class SessionCreate(BaseModel):
    title: str = "新会话"


class SessionRename(BaseModel):
    title: str


@router.get("")
def list_sessions():
    return {"sessions": memory_service.list_sessions()}


@router.post("")
def create_session(payload: SessionCreate):
    return memory_service.create_session(payload.title)


@router.get("/{session_id}")
def get_session(session_id: str):
    session = memory_service.list_sessions()
    target = next((s for s in session if s["id"] == session_id), None)
    if target is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    target["messages"] = memory_service.get_history(session_id)
    return target


@router.patch("/{session_id}")
def rename_session(session_id: str, payload: SessionRename):
    updated = memory_service.rename_session(session_id, payload.title)
    if updated is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    return updated


@router.delete("/{session_id}")
def delete_session(session_id: str):
    if not memory_service.delete_session(session_id):
        raise HTTPException(status_code=404, detail="会话不存在")
    return {"status": "deleted"}
