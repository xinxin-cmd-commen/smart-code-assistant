"""对话链路相关 Pydantic 请求 / 响应模型。"""

from pydantic import BaseModel


class ChatRequest(BaseModel):
    session_id: str
    message: str


class ChatContext(BaseModel):
    """上下文组装结果，供流式接口与前端调试使用。"""

    intent: str
    intent_source: str
    retrieved_context: list[dict]
    execute_result: dict | None = None
    messages: list[dict]
