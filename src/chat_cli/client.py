"""LLM 客户端：把 OpenAI SDK 包一层，方便测试注入，并带自动重试。

DeepSeek 的接口兼容 OpenAI 协议，所以直接用 openai SDK，只换 base_url。
"""

from __future__ import annotations

import os
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

from chat_cli.cost import Usage
from chat_cli.errors import is_retryable

DEFAULT_MODEL = "deepseek-chat"
DEFAULT_BASE_URL = "https://api.deepseek.com"


@dataclass
class ChatResult:
    """一次非流式调用的结果。"""

    text: str
    usage: Usage


def build_client(api_key: str | None = None, base_url: str = DEFAULT_BASE_URL) -> Any:
    """构造真实的 OpenAI 兼容客户端；没有 key 时给出明确的错误。"""
    from openai import OpenAI

    key = api_key or os.environ.get("DEEPSEEK_API_KEY")
    if not key:
        raise RuntimeError(
            "缺少 DEEPSEEK_API_KEY。请先设置环境变量：$env:DEEPSEEK_API_KEY = 'sk-...'"
        )
    return OpenAI(api_key=key, base_url=base_url)


class LLMClient:
    """把 SDK 的调用包成两个方法：chat（一次性）和 stream（逐字）。

    遇到超时、限流、5xx 会自动重试（指数退避）。
    """

    def __init__(
        self,
        client: Any,
        model: str = DEFAULT_MODEL,
        retries: int = 2,
        retry_delay: float = 1.0,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._client = client
        self.model = model
        self.retries = retries
        self.retry_delay = retry_delay
        self._sleep = sleep

    def _call(self, fn: Callable[[], Any]) -> Any:
        """执行一次调用；可重试的错误按 1s、2s、4s 退避。"""
        attempt = 0
        while True:
            try:
                return fn()
            except Exception as exc:  # noqa: BLE001  需要根据异常类型决定是否重试
                if attempt >= self.retries or not is_retryable(exc):
                    raise
                self._sleep(self.retry_delay * (2**attempt))
                attempt += 1

    def chat(self, messages: list[dict[str, str]]) -> ChatResult:
        response = self._call(
            lambda: self._client.chat.completions.create(
                model=self.model,
                messages=messages,
            )
        )
        choice = response.choices[0]
        usage = response.usage
        return ChatResult(
            text=choice.message.content or "",
            usage=Usage(
                prompt_tokens=getattr(usage, "prompt_tokens", 0),
                completion_tokens=getattr(usage, "completion_tokens", 0),
            ),
        )

    def stream(self, messages: list[dict[str, str]]) -> Iterator[str]:
        """逐块产出文本增量。"""
        response = self._call(
            lambda: self._client.chat.completions.create(
                model=self.model,
                messages=messages,
                stream=True,
            )
        )
        for chunk in response:
            if not getattr(chunk, "choices", None):
                continue
            delta = chunk.choices[0].delta
            content = getattr(delta, "content", None)
            if content:
                yield content
