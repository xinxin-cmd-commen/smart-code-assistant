"""PDF 解析（pypdf 提取文本，扫描版可能无法识别）。"""

from pathlib import Path

from app.rag.parsers.base import BaseParser, ParserError


class PdfParser(BaseParser):
    extensions = (".pdf",)

    def parse(self, file_path: str) -> str:
        path = Path(file_path)
        if not path.exists():
            raise ParserError(f"文件不存在: {file_path}")
        try:
            from pypdf import PdfReader

            reader = PdfReader(str(path))
            pages = [page.extract_text() or "" for page in reader.pages]
            text = "\n".join(pages).strip()
            if not text:
                raise ParserError("PDF 未提取到文本（可能为扫描版）")
            return text
        except ParserError:
            raise
        except Exception as e:
            raise ParserError(f"PDF 解析失败: {e}") from e
