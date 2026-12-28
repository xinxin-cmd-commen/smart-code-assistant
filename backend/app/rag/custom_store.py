"""自建文档库：与内置库隔离，文档元数据落 SQLite，切片入独立 FAISS。"""

from app.config import DATA_DIR
from app.memory import document_repo
from app.rag.base_store import FaissStore


class CustomStore:
    def __init__(self) -> None:
        self.store = FaissStore("custom", str(DATA_DIR / "custom"))

    def add_document(
        self,
        file_name: str,
        file_path: str,
        doc_format: str,
        tags: str,
        source: str,
        chunks: list[dict],
    ) -> dict:
        doc = document_repo.add_document(file_name, file_path, doc_format, tags, source)
        extra_meta = {
            "file_name": file_name,
            "tags": tags,
            "source": source,
            "format": doc_format,
        }
        self.store.add(chunks, doc_id=str(doc["id"]), extra_meta=extra_meta)
        self.store.save()
        return doc

    def search(self, query: str, topk: int, tag: str | None = None) -> list[dict]:
        results = self.store.search(query, topk)
        if tag:
            results = [r for r in results if tag in (r.get("tags") or "")]
        return results

    def delete_doc(self, doc_id: int) -> bool:
        if document_repo.get_document(doc_id) is None:
            return False
        self.store.remove_doc(str(doc_id))
        document_repo.delete_document(doc_id)
        self.store.save()
        return True

    def list_documents(self, tag: str | None = None) -> list[dict]:
        return document_repo.list_documents(tag)
