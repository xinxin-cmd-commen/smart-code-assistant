"""知识库 / 文档接口：上传或本机路径入库、单次解析、列表、单篇删除、检索测试。"""

import shutil
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel

from app.config import DATA_DIR, get_settings
from app.rag import ingester
from app.rag.chunking import chunk_document
from app.rag.parsers.base import ParserError
from app.rag.parsers.registry import parse_file, supported_extensions
from app.rag.retriever import get_retriever

router = APIRouter(prefix="/api/rag", tags=["rag"])
settings = get_settings()
UPLOAD_DIR = DATA_DIR / "uploads"


class PathIngest(BaseModel):
    file_path: str
    tags: str = ""


class PathParse(BaseModel):
    file_path: str


def _safe_ext(path: Path) -> None:
    if path.suffix.lower() not in supported_extensions():
        raise ParserError(f"不支持的文件格式: {path.suffix or '未知'}")


@router.get("/documents", summary="知识库文档列表（可按标签过滤）")
def list_documents(tag: str | None = Query(default=None)):
    retriever = get_retriever()
    return {"documents": retriever.custom.list_documents(tag)}


@router.delete("/documents/{doc_id}", summary="单篇删除整组切片")
def delete_document(doc_id: int):
    retriever = get_retriever()
    if not retriever.custom.delete_doc(doc_id):
        raise HTTPException(status_code=404, detail="文档不存在")
    return {"status": "deleted"}


@router.post("/ingest/path", summary="本机路径读取并入库")
def ingest_by_path(payload: PathIngest):
    path = Path(payload.file_path)
    if not path.exists():
        raise HTTPException(status_code=400, detail=f"文件不存在: {payload.file_path}")
    try:
        _safe_ext(path)
        doc = ingester.ingest_file(str(path), tags=payload.tags, source="path")
    except ParserError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return {"status": "ingested", "document": doc}


@router.post("/ingest/upload", summary="上传文件并入库")
async def ingest_by_upload(
    file: UploadFile = File(...),
    tags: str = Form(default=""),
):
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    tmp_path = UPLOAD_DIR / file.filename
    try:
        with tmp_path.open("wb") as f:
            shutil.copyfileobj(file.file, f)
        doc = ingester.ingest_file(str(tmp_path), tags=tags, source="upload")
    except ParserError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    finally:
        if tmp_path.exists():
            tmp_path.unlink()
    return {"status": "ingested", "document": doc}


@router.post("/parse/path", summary="单次解析本机路径（不入库）")
def parse_by_path(payload: PathParse):
    path = Path(payload.file_path)
    if not path.exists():
        raise HTTPException(status_code=400, detail=f"文件不存在: {payload.file_path}")
    try:
        _safe_ext(path)
        text = parse_file(str(path))
    except ParserError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    chunks = chunk_document(text)
    return {
        "file_name": path.name,
        "format": path.suffix.lower(),
        "text": text,
        "chunks": chunks,
    }


@router.post("/parse/upload", summary="单次解析上传文件（不入库）")
async def parse_by_upload(file: UploadFile = File(...)):
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    tmp_path = UPLOAD_DIR / file.filename
    try:
        with tmp_path.open("wb") as f:
            shutil.copyfileobj(file.file, f)
        _safe_ext(tmp_path)
        text = parse_file(str(tmp_path))
    except ParserError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    finally:
        if tmp_path.exists():
            tmp_path.unlink()
    chunks = chunk_document(text)
    return {"file_name": file.filename, "format": tmp_path.suffix.lower(), "text": text, "chunks": chunks}


@router.get("/search", summary="检索测试：返回统一检索结果")
def search(q: str = Query(...), topk: int | None = Query(default=None), tag: str | None = Query(default=None)):
    retriever = get_retriever()
    return {"query": q, "results": retriever.search(q, topk=topk, tag=tag)}
