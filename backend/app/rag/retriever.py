"""统一检索调度：内置库（按语言命中）+ 自建库合并、去重、排序。"""

from app.config import get_settings
from app.rag.builtin_store import BuiltinStore
from app.rag.custom_store import CustomStore
from app.rag.lang_detect import detect_lang

settings = get_settings()


class Retriever:
    def __init__(self) -> None:
        self.builtin = BuiltinStore()
        self.custom = CustomStore()

    def search(self, query: str, topk: int | None = None, tag: str | None = None) -> list[dict]:
        topk = topk or settings.rag_topk
        lang = detect_lang(query)
        builtin_hits = self.builtin.search(lang, query, topk)
        custom_hits = self.custom.search(query, topk, tag)
        return self._merge(builtin_hits + custom_hits, topk)

    @staticmethod
    def _merge(hits: list[dict], topk: int) -> list[dict]:
        seen: set[str] = set()
        merged: list[dict] = []
        for hit in sorted(hits, key=lambda x: x["score"], reverse=True):
            key = hit["content"].strip()
            if key in seen:
                continue
            seen.add(key)
            merged.append(hit)
            if len(merged) >= topk:
                break
        return merged


_retriever: Retriever | None = None


def get_retriever() -> Retriever:
    global _retriever
    if _retriever is None:
        _retriever = Retriever()
    return _retriever
