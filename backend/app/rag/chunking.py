"""父子切块：父块保持语义完整，子块用于精细检索，命中后回带父块上下文。"""

import re

DEFAULT_PARENT_MAX = 800
DEFAULT_CHILD_MAX = 300
DEFAULT_OVERLAP = 50


def _split_paragraphs(text: str) -> list[str]:
    """按空行 / 标题切出原始段落。"""
    blocks = re.split(r"\n\s*\n", text.strip())
    return [b.strip() for b in blocks if b.strip()]


def _split_long_block(block: str, max_len: int) -> list[str]:
    """超长父块按句子边界二次切分。"""
    if len(block) <= max_len:
        return [block]
    sentences = re.split(r"(?<=[。！？!?；;])", block)
    parts: list[str] = []
    current = ""
    for sent in sentences:
        if len(current) + len(sent) > max_len and current:
            parts.append(current.strip())
            current = sent
        else:
            current += sent
    if current.strip():
        parts.append(current.strip())
    return parts


def split_parent_blocks(text: str, parent_max: int = DEFAULT_PARENT_MAX) -> list[str]:
    paragraphs = _split_paragraphs(text)
    parents: list[str] = []
    for para in paragraphs:
        parents.extend(_split_long_block(para, parent_max))
    return parents


def _sliding_window(text: str, window: int, overlap: int) -> list[str]:
    if len(text) <= window:
        return [text]
    step = max(window - overlap, 1)
    chunks = []
    start = 0
    while start < len(text):
        chunks.append(text[start : start + window])
        start += step
    return chunks


def chunk_document(
    text: str,
    parent_max: int = DEFAULT_PARENT_MAX,
    child_max: int = DEFAULT_CHILD_MAX,
    overlap: int = DEFAULT_OVERLAP,
) -> list[dict]:
    """返回子块列表，每项含 parent_id 与父块全文 parent_content。"""
    children: list[dict] = []
    parents = split_parent_blocks(text, parent_max)
    for p_idx, parent in enumerate(parents):
        child_texts = _sliding_window(parent, child_max, overlap)
        for c_idx, child in enumerate(child_texts):
            children.append(
                {
                    "parent_id": f"p{p_idx}",
                    "content": child,
                    "parent_content": parent,
                    "metadata": {"parent_index": p_idx, "child_index": c_idx},
                }
            )
    return children
