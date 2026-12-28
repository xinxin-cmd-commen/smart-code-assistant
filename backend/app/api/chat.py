"""对话接口：SSE 流式返回大模型回复增量。"""

import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.services import chat_service

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    session_id: str
    message: str


@router.post("", summary="流式对话（SSE）")
def chat(payload: ChatRequest):
    ctx = chat_service.prepare_context(payload.session_id, payload.message)
    if ctx is None:
        raise HTTPException(status_code=404, detail="会话不存在")

    def event_stream():
        yield _sse({"type": "meta", "intent": ctx["intent"], "intent_source": ctx["intent_source"]})
        answer_parts: list[str] = []
        try:
            for delta in chat_service.stream_reply(ctx["messages"]):
                answer_parts.append(delta)
                yield _sse({"type": "delta", "content": delta})
            answer = "".join(answer_parts)
            chat_service.persist_turn(payload.session_id, payload.message, answer)
            yield _sse({"type": "done", "answer": answer})
        except Exception as e:  # noqa: BLE001 - 流式错误回传前端，不阻断主服务
            yield _sse({"type": "error", "message": str(e)})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def _sse(data: dict) -> str:
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
