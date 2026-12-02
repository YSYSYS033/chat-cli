"""LLMClient 的测试：用假的 SDK 对象，完全不联网。"""

from __future__ import annotations

from chat_cli.client import LLMClient
from fakes import FakeClient


def test_chat_returns_text_and_usage() -> None:
    client = LLMClient(FakeClient(text="你好，世界", prompt_tokens=12, completion_tokens=6))

    result = client.chat([{"role": "user", "content": "hi"}])

    assert result.text == "你好，世界"
    assert result.usage.prompt_tokens == 12
    assert result.usage.completion_tokens == 6
    assert result.usage.total_tokens == 18


def test_stream_yields_chunks_in_order() -> None:
    client = LLMClient(FakeClient(chunks=("你", "好", "呀")))

    pieces = list(client.stream([{"role": "user", "content": "hi"}]))

    assert pieces == ["你", "好", "呀"]


def test_stream_skips_empty_deltas() -> None:
    client = LLMClient(FakeClient(chunks=("A", None, "", "B")))

    pieces = list(client.stream([{"role": "user", "content": "hi"}]))

    assert pieces == ["A", "B"]
