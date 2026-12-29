"""提示词模板组装：系统提示 + 长期记忆 + 检索上下文 + 历史 + 当前问题。"""

from typing import Optional

from app.config import get_settings

settings = get_settings()

SYSTEM_ROLE = (
    "你是一个严谨、专业的资深编程助手。回答要求：\n"
    "- 优先结合下方提供的长期记忆与检索上下文作答；上下文不足时依据自身知识回答，不要编造未提供的事实。\n"
    "- 给出的代码应可直接运行，注明所用语言；必要时补充说明与注意事项。\n"
    "- 条理清晰，先给结论或核心代码，再展开解释。"
)


def _format_memory(items: Optional[list[dict]]) -> str:
    if not items:
        return ""
    lines = []
    for item in items:
        mtype = item.get("type", "")
        content = item.get("content", "")
        tags = item.get("tags", "")
        prefix = "偏好" if mtype == "preference" else "事实"
        tag_part = f"（标签：{tags}）" if tags else ""
        lines.append(f"- [{prefix}] {content}{tag_part}")
    return "以下是需要参考的用户长期记忆：\n" + "\n".join(lines)


def _format_retrieved(chunks: Optional[list[dict]]) -> str:
    if not chunks:
        return ""
    lines = []
    for idx, chunk in enumerate(chunks, start=1):
        if isinstance(chunk, str):
            lines.append(f"[{idx}] {chunk}")
        else:
            content = chunk.get("content", "")
            meta = chunk.get("metadata", {}) or {}
            source = meta.get("file_name") or meta.get("source") or ""
            src_part = f"（来源：{source}）" if source else ""
            lines.append(f"[{idx}] {content}{src_part}")
    return "以下是检索到的参考资料：\n" + "\n".join(lines)


def build_system_prompt(
    long_term_context: Optional[list[dict]] = None,
    retrieved_context: Optional[list[dict]] = None,
) -> str:
    """组装系统提示：角色设定 + 长期记忆 + 检索上下文。"""
    sections = [SYSTEM_ROLE]
    memory_text = _format_memory(long_term_context)
    if memory_text:
        sections.append(memory_text)
    retrieved_text = _format_retrieved(retrieved_context)
    if retrieved_text:
        sections.append(retrieved_text)
    return "\n\n".join(sections)


def _sanitize_history(history: list[dict]) -> list[dict]:
    allowed = {"user", "assistant", "system"}
    cleaned = []
    for msg in history or []:
        role = msg.get("role")
        content = msg.get("content")
        if role in allowed and content:
            cleaned.append({"role": role, "content": content})
    return cleaned


EXTRACT_SYSTEM = (
    "从用户与助手的对话中，抽取值得长期记住的用户信息，只抽取明确的偏好与固定事实：\n"
    "- preference：用户的喜好、习惯、表达风格、技术倾向等\n"
    "- fact：稳定的客观事实，如所用语言、框架、环境等\n"
    "只输出 JSON 数组，不要解释；每项格式："
    '{"type": "preference|fact", "content": "简明内容", "tags": "逗号分隔标签"}。'
    "没有可抽取内容时输出空数组 []。"
)


def build_extract_messages(history: list[dict]) -> list[dict]:
    """组装长期记忆抽取请求消息。"""
    return [
        {"role": "system", "content": EXTRACT_SYSTEM},
        {"role": "user", "content": "\n".join(f"{m.get('role')}: {m.get('content')}" for m in history)},
    ]


def _estimate_tokens(text: str) -> int:
    """保守估算 token 数：中文/全角按 1 字≈1 token，ASCII 按 4 字符≈1 token。"""
    if not text:
        return 0
    ascii_len = sum(1 for ch in text if ord(ch) < 128)
    cjk_len = len(text) - ascii_len
    return cjk_len + (ascii_len + 3) // 4


def _trim_by_budget(items: list, content_key: str, budget: int) -> list[dict]:
    """按字符/token 预算逐条保留，超出则丢弃靠后的条目（列表顺序即相关度优先级）。"""
    kept: list[dict] = []
    used = 0
    for item in items or []:
        content = item.get(content_key, "") if isinstance(item, dict) else (item or "")
        cost = _estimate_tokens(content)
        if kept and used + cost > budget:
            break
        kept.append(item)
        used += cost
    return kept


def _trim_history(history: list[dict], budget: int) -> list[dict]:
    """历史保留最近轮次；超预算时从最旧的消息开始丢弃。"""
    cleaned = _sanitize_history(history)
    kept: list[dict] = []
    used = 0
    for msg in reversed(cleaned):
        cost = _estimate_tokens(msg.get("content", ""))
        if kept and used + cost > budget:
            break
        kept.append(msg)
        used += cost
    kept.reverse()
    return kept


def build_messages(
    history: list[dict],
    user_query: str,
    long_term_context: Optional[list[dict]] = None,
    retrieved_context: Optional[list[dict]] = None,
) -> list[dict]:
    """组装完整请求消息：system + 历史 + 当前问题；上下文按预算裁剪。"""
    memory_items = _trim_by_budget(long_term_context, "content", settings.memory_char_budget)
    retrieved_items = _trim_by_budget(retrieved_context, "content", settings.rag_char_budget)
    trimmed_history = _trim_history(history, settings.history_char_budget)

    system_prompt = build_system_prompt(memory_items, retrieved_items)
    messages: list[dict] = [{"role": "system", "content": system_prompt}]
    messages.extend(trimmed_history)
    messages.append({"role": "user", "content": user_query})
    return messages
