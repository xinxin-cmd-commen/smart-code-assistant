"""FastAPI 入口：中间件装配、路由挂载与初始化。

启动方式（在 backend/ 目录下）：
    uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import chat, execute, intent, memory, rag, sessions
from app.config import get_settings
from app.memory.db import init_db
from app.rag.ingester import init_builtin_seed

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

app.include_router(sessions.router)
app.include_router(memory.router)
app.include_router(intent.router)
app.include_router(rag.router)
app.include_router(execute.router)
app.include_router(chat.router)


@app.on_event("startup")
def startup() -> None:
    init_db()
    init_builtin_seed()


@app.get("/health", summary="健康检查")
async def health() -> dict:
    return {"status": "ok", "service": "smart-code-assistant"}
