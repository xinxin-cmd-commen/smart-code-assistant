"""纯文本解析：Markdown / TXT / 代码 / JSON / YAML / XML / HTML 等。"""

from pathlib import Path

from app.rag.parsers.base import BaseParser, ParserError

TEXT_EXTENSIONS = (
    ".md", ".txt", ".py", ".js", ".ts", ".sql", ".json", ".yaml", ".yml",
    ".xml", ".html", ".htm", ".csv", ".ini", ".cfg", ".log",
)


class TextParser(BaseParser):
    extensions = TEXT_EXTENSIONS

    def parse(self, file_path: str) -> str:
        path = Path(file_path)
        if not path.exists():
            raise ParserError(f"文件不存在: {file_path}")
        try:
            return path.read_text(encoding="utf-8", errors="replace")
        except Exception as e:
            raise ParserError(f"文本读取失败: {e}") from e
