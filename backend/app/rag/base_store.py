"""单库 FAISS 索引封装：嵌入入库、相似度检索、按文档删除、落盘与重启加载。"""

import json
from pathlib import Path

import faiss
import numpy as np

from app.rag.embeddings import embed_query, embed_texts


class FaissStore:
    def __init__(self, name: str, dir_path: str):
        self.name = name
        self.dir = Path(dir_path)
        self.index: faiss.Index | None = None
        self.items: list[dict] = []
        self._load()

    @staticmethod
    def _build_index(vectors: list[list[float]]) -> faiss.Index:
        dim = len(vectors[0])
        index = faiss.IndexFlatIP(dim)
        if vectors:
            index.add(np.asarray(vectors, dtype="float32"))
        return index

    def add(self, chunks: list[dict], doc_id: str | None = None, extra_meta: dict | None = None) -> None:
        texts = [c["content"] for c in chunks]
        vectors = embed_texts(texts)
        if self.index is None:
            self.index = self._build_index(vectors)
        else:
            self.index.add(np.asarray(vectors, dtype="float32"))
        for chunk in chunks:
            item = {
                "doc_id": doc_id,
                "content": chunk["content"],
                "parent_content": chunk.get("parent_content", ""),
                "metadata": chunk.get("metadata", {}),
            }
            if extra_meta:
                item.update(extra_meta)
            self.items.append(item)

    def search(self, query: str, topk: int) -> list[dict]:
        if self.index is None or self.index.ntotal == 0:
            return []
        query_vec = np.asarray([embed_query(query)], dtype="float32")
        scores, idxs = self.index.search(query_vec, min(topk, self.index.ntotal))
        results: list[dict] = []
        for score, idx in zip(scores[0], idxs[0]):
            if idx < 0:
                continue
            item = dict(self.items[idx])
            item["score"] = float(score)
            results.append(item)
        return results

    @property
    def is_empty(self) -> bool:
        return not self.items

    def remove_doc(self, doc_id: str) -> None:
        self.items = [it for it in self.items if it.get("doc_id") != doc_id]
        vectors = embed_texts([it["content"] for it in self.items]) if self.items else []
        self.index = self._build_index(vectors) if vectors else None

    def save(self) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        if self.index is not None:
            # faiss C++ 文件 IO 对中文路径支持差，序列化为 bytes 后由 Python 层写盘
            data = faiss.serialize_index(self.index)
            (self.dir / "index.faiss").write_bytes(bytes(data))
        (self.dir / "meta.json").write_text(
            json.dumps(self.items, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def _load(self) -> None:
        idx_file = self.dir / "index.faiss"
        meta_file = self.dir / "meta.json"
        if idx_file.exists() and meta_file.exists():
            raw = np.frombuffer(idx_file.read_bytes(), dtype=np.uint8)
            self.index = faiss.deserialize_index(raw)
            self.items = json.loads(meta_file.read_text(encoding="utf-8"))
