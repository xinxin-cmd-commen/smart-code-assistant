"""规则兜底路由：关键词 / 正则匹配意图类别。

优先级从高到低，命中即返回；路由器不识别编程语言，语言识别在检索阶段处理。
"""

import re

# 标准化意图类别
KNOWLEDGE_QA = "knowledge_qa"
MODIFY_CODE = "modify_code"
EXECUTE_COMMAND = "execute_command"
EXPLAIN_DOC = "explain_doc"
CHITCHAT = "chitchat"

INTENTS = (KNOWLEDGE_QA, MODIFY_CODE, EXECUTE_COMMAND, EXPLAIN_DOC, CHITCHAT)

# (意图, 正则模式)；顺序即优先级
RULES: list[tuple[str, re.Pattern]] = [
    (
        EXECUTE_COMMAND,
        re.compile(r"(运行|执行|跑一下|跑跑|测试一下|编译|执行命令|运行脚本|跑代码|运行代码|install|npm run)", re.I),
    ),
    (
        MODIFY_CODE,
        re.compile(r"(修改|改一下|改代码|编写|写一个|补全|重构|优化|修复|修个|bug|报错|异常|函数|实现|代码|脚本|class\s+\w|def\s+\w)", re.I),
    ),
    (
        EXPLAIN_DOC,
        re.compile(r"(解释.{0,6}(文档|文件)|总结.{0,6}(文档|文件|内容)|分析.{0,6}(文档|文件)|读取.{0,4}文件|这份文档|这份文件|这篇文档)", re.I),
    ),
    (
        KNOWLEDGE_QA,
        re.compile(r"(什么是|为什么|怎么|如何|区别|原理|教程|是什么|含义|用法|对比|区别在于)", re.I),
    ),
    (
        CHITCHAT,
        re.compile(r"(你好|您好|hi|hello|嗨|在吗|谢谢|感谢|再见|拜拜|早上好|晚上好)", re.I),
    ),
]

DEFAULT_INTENT = KNOWLEDGE_QA


def rule_classify(text: str) -> tuple[str, str]:
    """按规则匹配，返回 (意图, 命中说明)。未命中返回默认意图。"""
    for intent, pattern in RULES:
        m = pattern.search(text)
        if m:
            return intent, f"rule:{m.group(0)}"
    return DEFAULT_INTENT, "rule:default"
