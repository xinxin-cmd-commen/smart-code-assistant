"""代码执行接口：在沙箱子进程中运行 Python 代码并返回结果。"""

from fastapi import APIRouter
from pydantic import BaseModel

from app.sandbox.executor import get_executor

router = APIRouter(prefix="/api/execute", tags=["execute"])


class ExecuteRequest(BaseModel):
    code: str
    language: str = "python"


@router.post("", summary="执行代码（沙箱隔离，支持 Python/Node/PowerShell）")
def execute(payload: ExecuteRequest):
    result = get_executor().run(payload.code, payload.language)
    return result.to_dict()
