"""长期记忆接口：列表、写入、删除。"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.memory import memory_service

router = APIRouter(prefix="/api/memory", tags=["memory"])


class MemoryCreate(BaseModel):
    type: str  # preference / fact
    content: str
    tags: str = ""
    source: str = ""


@router.get("")
def list_memory(
    type: str | None = Query(default=None, description="preference / fact"),
    tag: str | None = Query(default=None),
):
    return {"memories": memory_service.list_memory(memory_type=type, tag=tag)}


@router.post("")
def save_memory(payload: MemoryCreate):
    try:
        return memory_service.save_memory(
            memory_type=payload.type,
            content=payload.content,
            tags=payload.tags,
            source=payload.source,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{memory_id}")
def delete_memory(memory_id: int):
    if not memory_service.delete_memory(memory_id):
        raise HTTPException(status_code=404, detail="记忆不存在")
    return {"status": "deleted"}
