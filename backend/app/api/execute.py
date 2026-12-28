"""代码执行接口：在沙箱子进程中运行 Python 代码并返回结果。"""

from fastapi import APIRouter
from pydantic import BaseModel

from app.sandbox.executor import get_executor

router = APIRouter(prefix="/api/execute", tags=["execute"])


class ExecuteRequest(BaseModel):
    code: str


@router.post("", summary="执行 Python 代码（沙箱隔离）")
def execute(payload: ExecuteRequest):
    result = get_executor().run(payload.code)
    return result.to_dict()
