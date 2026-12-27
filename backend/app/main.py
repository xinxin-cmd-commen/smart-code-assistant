"""FastAPI 入口：中间件装配与路由挂载。

启动方式（在 backend/ 目录下）：
    uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings

settings = get_settings()

app = FastAPI(
    title="智能代码助手",
    description="意图路由 + RAG 分库 + 分层记忆 + 沙箱执行的代码辅助后端",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", summary="健康检查")
async def health() -> dict:
    return {"status": "ok", "service": "smart-code-assistant"}
