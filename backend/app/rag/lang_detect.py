"""问题语言轻量识别：命中则只检索对应内置库，未命中跨库检索。

路由器只分意图，语言识别在检索阶段处理；此处仅做关键词 / 正则粗判。
"""

import re

PYTHON = "python"
JAVASCRIPT = "javascript"
SQL = "sql"

_LANG_PATTERNS: list[tuple[str, re.Pattern]] = [
    (
        PYTHON,
        re.compile(
            r"(\bdef\s+\w+|^\s*import\s+\w+|^\s*from\s+\w+\s+import|print\s*\(|lambda\s+\w+|__name__|self\s*\.)",
            re.M,
        ),
    ),
    (
        JAVASCRIPT,
        re.compile(
            r"(\bfunction\s+\w+|\bconst\s+\w+|\blet\s+\w+|\bvar\s+\w+|=>|console\.log|require\s*\(|module\.exports|=>\s*\()",
            re.M,
        ),
    ),
    (
        SQL,
        re.compile(
            r"(\bSELECT\b|\bFROM\b|\bWHERE\b|\bINSERT\b|\bCREATE\s+TABLE\b|\bCOUNT\s*\()",
            re.I,
        ),
    ),
]


def detect_lang(text: str) -> str | None:
    """返回 python / javascript / sql；未命中返回 None（跨内置库检索）。"""
    text = text or ""
    for lang, pattern in _LANG_PATTERNS:
        if pattern.search(text):
            return lang
    return None
