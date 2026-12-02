"""测试用的假 SDK 对象：模拟 openai 客户端的结构，不联网。"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any


def _chunk(text: str | None) -> SimpleNamespace:
    return SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=text))])


class FakeCompletions:
    """模拟 client.chat.completions。"""

    def __init__(
        self,
        text: str = "你好",
        prompt_tokens: int = 10,
        completion_tokens: int = 5,
        chunks: tuple[str | None, ...] = ("你", None, "好"),
    ) -> None:
        self.text = text
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens
        self.chunks = chunks
        self.calls: list[dict[str, Any]] = []

    def create(self, **kwargs: object) -> object:
        snapshot = dict(kwargs)
        if "messages" in snapshot:
            snapshot["messages"] = [dict(item) for item in snapshot["messages"]]  # type: ignore[arg-type]
        self.calls.append(snapshot)
        if kwargs.get("stream"):
            return iter([_chunk(piece) for piece in self.chunks])
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=self.text))],
            usage=SimpleNamespace(
                prompt_tokens=self.prompt_tokens,
                completion_tokens=self.completion_tokens,
            ),
        )


class FakeClient:
    """模拟 openai.OpenAI 实例。"""

    def __init__(self, **kwargs: object) -> None:
        self.completions = FakeCompletions(**kwargs)
        self.chat = SimpleNamespace(completions=self.completions)
