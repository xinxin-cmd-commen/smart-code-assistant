"""解析器抽象接口：新增格式实现 BaseParser 并注册即可。"""

from abc import ABC, abstractmethod


class ParserError(Exception):
    """文档解析失败，上层捕获后返回明确提示，不中断主服务。"""


class BaseParser(ABC):
    extensions: tuple[str, ...] = ()

    @abstractmethod
    def parse(self, file_path: str) -> str:
        """提取纯文本内容；失败抛 ParserError。"""
