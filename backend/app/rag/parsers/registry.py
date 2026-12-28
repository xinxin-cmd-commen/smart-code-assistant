"""解析器注册表：按扩展名选择解析器，统一入口。"""

from pathlib import Path

from app.rag.parsers.base import ParserError
from app.rag.parsers.docx_parser import DocxParser
from app.rag.parsers.pdf import PdfParser
from app.rag.parsers.table import TableParser
from app.rag.parsers.text import TextParser

# 顺序即优先级：表格优先于纯文本（.csv 归表格解析）
_PARSERS = [TableParser(), PdfParser(), DocxParser(), TextParser()]
_BY_EXT: dict[str, object] = {}
for _parser in _PARSERS:
    for _ext in _parser.extensions:
        # 先注册的优先：表格优先于纯文本（.csv 归表格解析）
        if _ext not in _BY_EXT:
            _BY_EXT[_ext] = _parser


def supported_extensions() -> list[str]:
    return sorted(_BY_EXT.keys())


def parse_file(file_path: str) -> str:
    ext = Path(file_path).suffix.lower()
    parser = _BY_EXT.get(ext)
    if parser is None:
        raise ParserError(f"不支持的文件格式: {ext or '未知'}")
    return parser.parse(file_path)
