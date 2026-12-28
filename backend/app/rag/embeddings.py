"""BGE 中文本地嵌入：模型离线加载，向量归一化，落盘由各 FAISS 库负责。"""

import os

# 本机网络受限，HuggingFace 直连超时时走镜像；不覆盖已显式设置的端点
os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")

from sentence_transformers import SentenceTransformer

from app.config import get_settings

_model: SentenceTransformer | None = None


def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(get_settings().embedding_model)
    return _model


def embed_texts(texts: list[str]) -> list[list[float]]:
    model = _get_model()
    vectors = model.encode(texts, normalize_embeddings=True, convert_to_numpy=False)
    return [list(v) for v in vectors]


def embed_query(text: str) -> list[float]:
    return embed_texts([text])[0]
