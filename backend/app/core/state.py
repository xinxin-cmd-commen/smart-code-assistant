"""对话链路状态：LangGraph 节点间流转的数据结构。"""

from typing import Optional, TypedDict


class ChatState(TypedDict, total=False):
    """编排状态：从意图路由到上下文组装的各节点读写。"""

    session_id: str
    user_query: str

    # 意图路由结果
    intent: str
    intent_source: str
    intent_detail: str

    # 记忆
    history: list[dict]
    long_term_context: list[dict]

    # 检索与执行
    retrieved_context: list[dict]
    execute_result: Optional[dict]

    # 组装后给大模型的消息与最终回复
    messages: list[dict]
    answer: str
