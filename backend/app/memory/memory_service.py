"""记忆与会话业务编排：短期历史 + 长期记忆读写，供对话链路调用。"""

from typing import Optional

from app.config import get_settings
from app.memory import memory_repo, session_repo

settings = get_settings()


# ===== 会话 =====
def create_session(title: str = "新会话") -> dict:
    return session_repo.create_session(title)


def list_sessions() -> list[dict]:
    return session_repo.list_sessions()


def rename_session(session_id: str, title: str) -> Optional[dict]:
    return session_repo.rename_session(session_id, title)


def delete_session(session_id: str) -> bool:
    return session_repo.delete_session(session_id)


def append_message(session_id: str, role: str, content: str) -> dict:
    return session_repo.add_message(session_id, role, content)


def get_history(session_id: str) -> list[dict]:
    return session_repo.list_messages(session_id)


def get_recent_history(session_id: str) -> list[dict]:
    """取最近 N 轮对话（N 由配置 recent_turns 决定，按消息条数截取）。"""
    messages = session_repo.list_messages(session_id)
    limit = settings.recent_turns * 2
    return messages[-limit:] if limit > 0 else messages


# ===== 长期记忆 =====
def save_memory(memory_type: str, content: str, tags: str = "", source: str = "") -> dict:
    return memory_repo.add_memory(memory_type, content, tags, source)


def list_memory(memory_type: Optional[str] = None, tag: Optional[str] = None) -> list[dict]:
    return memory_repo.list_memory(memory_type, tag)


def delete_memory(memory_id: int) -> bool:
    return memory_repo.delete_memory(memory_id)


def get_long_term_context(keyword: Optional[str] = None) -> list[dict]:
    """按当前问题关键词检索相关长期记忆；topk 限制在 memory_topk 内。"""
    items = memory_repo.search_memory(keyword=keyword)
    return items[: settings.memory_topk]


def extract_and_save_memories(messages: list[dict]) -> list[dict]:
    """对话后由大模型抽取偏好/事实归档。

    抽取逻辑在 DeepSeek Provider 就绪后接入（步骤 4）；当前为占位接口。
    """
    raise NotImplementedError("长期记忆抽取待步骤 4 接入大模型后实现")
