"""Word .docx 解析：段落与表格文本（python-docx）。"""

from pathlib import Path

from app.rag.parsers.base import BaseParser, ParserError


class DocxParser(BaseParser):
    extensions = (".docx",)

    def parse(self, file_path: str) -> str:
        path = Path(file_path)
        if not path.exists():
            raise ParserError(f"文件不存在: {file_path}")
        try:
            from docx import Document

            doc = Document(str(path))
            parts = [p.text for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    cells = [cell.text.strip() for cell in row.cells]
                    if any(cells):
                        parts.append(" | ".join(cells))
            text = "\n".join(parts).strip()
            if not text:
                raise ParserError("Word 文档未提取到文本")
            return text
        except ParserError:
            raise
        except Exception as e:
            raise ParserError(f"Word 解析失败: {e}") from e
