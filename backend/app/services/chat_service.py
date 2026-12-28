"""对话链路业务编排：上下文准备、流式生成、落库与长期记忆抽取。"""

from typing import Iterator

from app.core.graph import run_pipeline
from app.llm.provider import get_provider
from app.memory import memory_service


def prepare_context(session_id: str, message: str) -> dict:
    """跑编排管线，组装大模型消息与上下文；会话不存在时返回 None。"""
    if memory_service.get_session(session_id) is None:
        return None

    state = run_pipeline(session_id, message)
    return {
        "intent": state.get("intent"),
        "intent_source": state.get("intent_source"),
        "retrieved_context": state.get("retrieved_context", []),
        "execute_result": state.get("execute_result"),
        "messages": state.get("messages", []),
    }


def stream_reply(messages: list[dict]) -> Iterator[str]:
    """逐块流式生成回复增量。"""
    yield from get_provider().chat_stream(messages)


def persist_turn(session_id: str, user_query: str, answer: str) -> None:
    """落库本轮对话并抽取长期记忆；抽取失败不阻断。"""
    memory_service.append_message(session_id, "user", user_query)
    if answer:
        memory_service.append_message(session_id, "assistant", answer)
    history = memory_service.get_history(session_id)
    memory_service.extract_and_save_memories(history)
