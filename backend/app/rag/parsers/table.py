"""CSV / Excel 解析（pandas / openpyxl），按行列转为文本。"""

from pathlib import Path

from app.rag.parsers.base import BaseParser, ParserError


class TableParser(BaseParser):
    extensions = (".csv", ".xlsx", ".xls")

    def parse(self, file_path: str) -> str:
        path = Path(file_path)
        if not path.exists():
            raise ParserError(f"文件不存在: {file_path}")
        try:
            import pandas as pd

            if path.suffix.lower() == ".csv":
                df = pd.read_csv(path)
            else:
                df = pd.read_excel(path)
            if df.empty:
                raise ParserError("表格为空")
            lines = [", ".join(map(str, df.columns))]
            for _, row in df.iterrows():
                lines.append(", ".join(map(str, row.tolist())))
            return "\n".join(lines)
        except ParserError:
            raise
        except Exception as e:
            raise ParserError(f"表格解析失败: {e}") from e
