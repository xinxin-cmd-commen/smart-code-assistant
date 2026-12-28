"""入库编排：文档解析 → 父子切块 → 写入对应库；内置种子初始化。

统一复用检索器单例持有的库实例，避免多实例内存索引不一致。
"""

from pathlib import Path

from app.rag.chunking import chunk_document
from app.rag.parsers.registry import parse_file
from app.rag.retriever import get_retriever


def ingest_file(file_path: str, tags: str = "", source: str = "upload") -> dict:
    """解析本机文件并入自建库；解析失败抛 ParserError，由上层捕获。"""
    text = parse_file(file_path)
    chunks = chunk_document(text)
    path = Path(file_path)
    return get_retriever().custom.add_document(
        file_name=path.name,
        file_path=file_path,
        doc_format=path.suffix.lower(),
        tags=tags,
        source=source,
        chunks=chunks,
    )


def ingest_text(text: str, file_name: str, tags: str = "", source: str = "seed") -> dict:
    """直接将文本写入自建库（测试 / 单次文本入库用）。"""
    chunks = chunk_document(text)
    return get_retriever().custom.add_document(
        file_name=file_name,
        file_path="",
        doc_format="text",
        tags=tags,
        source=source,
        chunks=chunks,
    )


def init_builtin_seed() -> None:
    """初始化 Python 种子知识库（占位核心语法切片）；JS / SQL 预留空库。

    幂等：已存在种子时跳过，避免重启重复入库。
    """
    builtin = get_retriever().builtin
    if not builtin.is_empty("python"):
        return
    for title, body in SEED_PYTHON:
        chunks = chunk_document(f"# {title}\n\n{body}")
        builtin.add("python", chunks)
    builtin.save_all()


# ===== Python 种子内容（占位，后续可由官方文档导入脚本扩充）=====
SEED_PYTHON: list[tuple[str, str]] = [
    (
        "变量与基本类型",
        "Python 变量无需声明类型，直接赋值即可。常见基本类型：整数 int、浮点数 float、字符串 str、布尔 bool。\n"
        "示例：`age = 18`、`name = \"Alice\"`、`ok = True`。用 `type(x)` 查看变量类型。",
    ),
    (
        "列表 list",
        "列表是有序可变序列，用方括号定义：`fruits = [\"a\", \"b\", \"c\"]`。\n"
        "常用操作：`append()` 末尾追加、`pop()` 删除末尾、`len()` 取长度、索引 `fruits[0]` 访问、切片 `fruits[1:3]`。",
    ),
    (
        "字典 dict",
        "字典是键值对映射，用花括号定义：`user = {\"name\": \"Bob\", \"age\": 20}`。\n"
        "通过 `user[\"name\"]` 取值，`user[\"key\"] = value` 写入；`keys()`、`values()`、`items()` 遍历键值。",
    ),
    (
        "函数 def",
        "用 `def` 定义函数：`def add(a, b): return a + b`。可设默认参数、返回值；`return` 返回结果。\n"
        "调用时按位置或关键字传参。",
    ),
    (
        "循环与条件",
        "`for x in 序列:` 遍历；`while 条件:` 循环。条件判断用 `if / elif / else`，缩进表示代码块。\n"
        "`break` 跳出循环，`continue` 跳过本次。",
    ),
    (
        "文件读写",
        "用 `with open(\"file.txt\", encoding=\"utf-8\") as f:` 打开文件，退出 with 自动关闭。\n"
        "`f.read()` 读取全部文本，`f.readlines()` 按行读取；写模式 `\"w\"`，追加 `\"a\"`。",
    ),
]
