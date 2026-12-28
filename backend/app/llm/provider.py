"""DeepSeek 自研 Provider：对话与流式输出封装。

编排层（LangGraph 节点）只引用本模块，不直接持有 HTTP 细节；模型层与编排层解耦。
接口走 DeepSeek 官方 OpenAI 兼容的 /chat/completions。
"""

import json
from typing import Iterator, Optional

import httpx

from app.config import get_settings


class DeepSeekProvider:
    def __init__(self) -> None:
        settings = get_settings()
        self.base_url = settings.deepseek_base_url.rstrip("/")
        self.model = settings.deepseek_model
        self.api_key = settings.api_key_resolved
        self.timeout = 60.0

    def _headers(self) -> dict:
        if not self.api_key:
            raise RuntimeError("未配置 DEEPSEEK_API_KEY（兼容 DEEPSEEK_APIKEY）环境变量")
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def _payload(self, messages: list[dict], stream: bool, temperature: float) -> dict:
        return {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "stream": stream,
        }

    def chat(self, messages: list[dict], temperature: float = 0.7) -> str:
        """非流式对话，返回完整回复文本。"""
        resp = httpx.post(
            f"{self.base_url}/chat/completions",
            headers=self._headers(),
            json=self._payload(messages, stream=False, temperature=temperature),
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

    def chat_stream(
        self, messages: list[dict], temperature: float = 0.7
    ) -> Iterator[str]:
        """流式对话，逐块生成回复增量文本。"""
        with httpx.stream(
            "POST",
            f"{self.base_url}/chat/completions",
            headers=self._headers(),
            json=self._payload(messages, stream=True, temperature=temperature),
            timeout=self.timeout,
        ) as resp:
            resp.raise_for_status()
            for line in resp.iter_lines():
                if not line or not line.startswith("data: "):
                    continue
                payload = line[len("data: ") :]
                if payload.strip() == "[DONE]":
                    break
                delta = json.loads(payload)["choices"][0].get("delta", {}).get("content", "")
                if delta:
                    yield delta


_provider: Optional[DeepSeekProvider] = None


def get_provider() -> DeepSeekProvider:
    global _provider
    if _provider is None:
        _provider = DeepSeekProvider()
    return _provider
