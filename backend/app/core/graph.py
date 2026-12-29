"""LangGraph 状态图编排：记忆 → 检索 → 执行 → 上下文组装。

节点只更新状态，模型调用由 provider 封装；流式生成在 API 层完成。
"""

import re

from langgraph.graph import END, START, StateGraph

from app.config import get_settings
from app.core.state import ChatState
from app.llm.prompts import build_messages
from app.memory import memory_service
from app.rag.retriever import get_retriever
from app.router.intent_router import classify
from app.sandbox.executor import get_executor

settings = get_settings()

_FENCE_RE = re.compile(r"```(\w*)\n(.*?)```", re.DOTALL)


def _extract_code_blocks(text: str) -> list[tuple[str, str]]:
    """提取 Markdown 围栏代码块，返回 [(语言标注, 代码), ...]。"""
    return [
        (m.group(1).lower(), m.group(2).strip())
        for m in _FENCE_RE.finditer(text or "")
        if m.group(2).strip()
    ]


def route_intent(state: ChatState) -> dict:
    result = classify(state["user_query"])
    return {
        "intent": result["intent"],
        "intent_source": result["source"],
        "intent_detail": result.get("detail", ""),
    }


def load_memory(state: ChatState) -> dict:
    history = memory_service.get_recent_history(state["session_id"])
    long_term = memory_service.get_long_term_context(keyword=state["user_query"])
    return {"history": history, "long_term_context": long_term}


def retrieve(state: ChatState) -> dict:
    chunks = get_retriever().search(state["user_query"], topk=settings.rag_topk)
    return {"retrieved_context": chunks}


def maybe_execute(state: ChatState) -> dict:
    """仅执行命令意图且消息含代码块时，送入沙箱执行，结果并入检索上下文。"""
    if state.get("intent") != "execute_command":
        return {"execute_result": None}

    blocks = _extract_code_blocks(state["user_query"])
    if not blocks:
        return {"execute_result": None}

    language, code = blocks[0]
    result = get_executor().run(code, language)
    context_entry = {
        "content": (
            f"沙箱执行结果（语言：{result.language}，状态：{result.status}，退出码：{result.exit_code}）：\n"
            f"标准输出：{result.stdout or '(无)'}\n"
            f"标准错误：{result.stderr or '(无)'}".strip()
        ),
        "metadata": {"source": "sandbox", "status": result.status, "language": result.language},
    }
    retrieved = list(state.get("retrieved_context", [])) + [context_entry]
    return {"execute_result": result.to_dict(), "retrieved_context": retrieved}


def assemble_messages(state: ChatState) -> dict:
    messages = build_messages(
        history=state.get("history", []),
        user_query=state["user_query"],
        long_term_context=state.get("long_term_context", []),
        retrieved_context=state.get("retrieved_context", []),
    )
    return {"messages": messages}


def _build_graph():
    graph = StateGraph(ChatState)
    graph.add_node("route_intent", route_intent)
    graph.add_node("load_memory", load_memory)
    graph.add_node("retrieve", retrieve)
    graph.add_node("maybe_execute", maybe_execute)
    graph.add_node("assemble_messages", assemble_messages)

    graph.add_edge(START, "route_intent")
    graph.add_edge("route_intent", "load_memory")
    graph.add_edge("load_memory", "retrieve")
    graph.add_edge("retrieve", "maybe_execute")
    graph.add_edge("maybe_execute", "assemble_messages")
    graph.add_edge("assemble_messages", END)
    return graph.compile()


_pipeline = _build_graph()


def run_pipeline(session_id: str, user_query: str) -> ChatState:
    """跑完整编排管线，返回组装好消息与上下文的状态。"""
    initial: ChatState = {"session_id": session_id, "user_query": user_query}
    return _pipeline.invoke(initial)
