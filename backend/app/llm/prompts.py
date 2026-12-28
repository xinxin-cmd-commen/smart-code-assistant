"""提示词模板组装：系统提示 + 长期记忆 + 检索上下文 + 历史 + 当前问题。"""

from typing import Optional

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


def build_messages(
    history: list[dict],
    user_query: str,
    long_term_context: Optional[list[dict]] = None,
    retrieved_context: Optional[list[dict]] = None,
) -> list[dict]:
    """组装完整请求消息：system + 历史 + 当前问题。"""
    system_prompt = build_system_prompt(long_term_context, retrieved_context)
    messages: list[dict] = [{"role": "system", "content": system_prompt}]
    messages.extend(_sanitize_history(history))
    messages.append({"role": "user", "content": user_query})
    return messages
