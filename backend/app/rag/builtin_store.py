"""内置编程语言分库：每种语言独立 FAISS 索引。"""

from app.config import DATA_DIR
from app.rag.base_store import FaissStore

BUILTIN_DIR = DATA_DIR / "builtin"
BUILTIN_LANGS = ("python", "javascript", "sql")


class BuiltinStore:
    def __init__(self) -> None:
        self._stores: dict[str, FaissStore] = {}

    def _store(self, lang: str) -> FaissStore:
        if lang not in self._stores:
            self._stores[lang] = FaissStore(lang, str(BUILTIN_DIR / lang))
        return self._stores[lang]

    def add(self, lang: str, chunks: list[dict]) -> None:
        self._store(lang).add(chunks)

    def is_empty(self, lang: str) -> bool:
        return self._store(lang).is_empty

    def search(self, lang: str | None, query: str, topk: int) -> list[dict]:
        if lang:
            return self._store(lang).search(query, topk)
        results: list[dict] = []
        for builtin_lang in BUILTIN_LANGS:
            results.extend(self._store(builtin_lang).search(query, topk))
        return results

    def save_all(self) -> None:
        for store in self._stores.values():
            store.save()
