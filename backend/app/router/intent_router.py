"""意图路由：优先 Ollama 本地小模型分类，失败 / 不可用回退规则正则。"""

import httpx

from app.config import get_settings
from app.router.rules import DEFAULT_INTENT, INTENTS, rule_classify

settings = get_settings()

SYSTEM_PROMPT = (
    "你是意图分类器。从以下标签中选择最匹配的一个，只输出标签英文本身，不要解释：\n"
    "- knowledge_qa：知识问答，概念、原理、用法、区别\n"
    "- modify_code：修改 / 编写 / 补全 / 重构 / 优化代码，修复 bug、报错、异常\n"
    "- execute_command：运行代码、执行命令、跑测试\n"
    "- explain_doc：解释、总结、归纳文档或文件内容（不涉及改代码）\n"
    "- chitchat：打招呼、寒暄、闲聊\n"
    "示例：\n"
    "用户：怎么安装 requests 库\n标签：knowledge_qa\n"
    "用户：帮我把这个函数改成异步\n标签：modify_code\n"
    "用户：这段代码报错了帮我修一下\n标签：modify_code\n"
    "用户：运行一下这个脚本\n标签：execute_command\n"
    "用户：总结一下这份文档讲了什么\n标签：explain_doc"
)

OLLAMA_TIMEOUT = 15.0


def _parse_intent(raw: str) -> str | None:
    """从模型输出中提取合法标签。"""
    s = raw.strip().strip("`。.:： \n")
    for intent in INTENTS:
        if intent in s:
            return intent
    return None


def _ollama_classify(text: str) -> str | None:
    """调用 Ollama 分类；任何异常或非法标签都返回 None，交由规则兜底。"""
    try:
        resp = httpx.post(
            f"{settings.ollama_base_url}/api/chat",
            json={
                "model": settings.intent_model,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": text},
                ],
                "stream": False,
                "options": {"temperature": 0},
            },
            timeout=OLLAMA_TIMEOUT,
        )
        resp.raise_for_status()
        content = resp.json().get("message", {}).get("content", "")
        return _parse_intent(content)
    except Exception:
        return None


def classify(text: str) -> dict:
    """返回 {intent, source, detail}。source 为 ollama 或 rules。"""
    text = (text or "").strip()
    if not text:
        return {"intent": DEFAULT_INTENT, "source": "rules", "detail": "empty input"}

    intent = _ollama_classify(text)
    if intent:
        return {"intent": intent, "source": "ollama", "detail": settings.intent_model}

    intent, reason = rule_classify(text)
    return {"intent": intent, "source": "rules", "detail": reason}
