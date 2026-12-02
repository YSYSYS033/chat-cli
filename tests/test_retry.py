"""重试逻辑的测试：不联网、不真的等待。"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from chat_cli import client as client_module
from chat_cli.client import LLMClient


class FlakyCompletions:
    """前 N 次抛错，之后成功。"""

    def __init__(self, failures: int = 2) -> None:
        self.failures = failures
        self.calls = 0

    def create(self, **kwargs: object) -> object:
        self.calls += 1
        if self.calls <= self.failures:
            raise RuntimeError("status 503")
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="ok"))],
            usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1),
        )


class FlakyClient:
    def __init__(self, failures: int = 2) -> None:
        self.completions = FlakyCompletions(failures)
        self.chat = SimpleNamespace(completions=self.completions)


def test_retries_then_succeeds(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(client_module, "is_retryable", lambda exc: True)
    delays: list[float] = []
    flaky = FlakyClient(failures=2)
    client = LLMClient(flaky, retries=3, retry_delay=1.0, sleep=delays.append)

    result = client.chat([{"role": "user", "content": "hi"}])

    assert result.text == "ok"
    assert flaky.completions.calls == 3
    assert delays == [1.0, 2.0]  # 指数退避


def test_gives_up_after_retries(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(client_module, "is_retryable", lambda exc: True)
    flaky = FlakyClient(failures=99)
    client = LLMClient(flaky, retries=2, retry_delay=0, sleep=lambda _: None)

    with pytest.raises(RuntimeError):
        client.chat([{"role": "user", "content": "hi"}])

    assert flaky.completions.calls == 3  # 1 次 + 重试 2 次


def test_non_retryable_error_fails_immediately(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(client_module, "is_retryable", lambda exc: False)
    flaky = FlakyClient(failures=99)
    client = LLMClient(flaky, retries=3, retry_delay=0, sleep=lambda _: None)

    with pytest.raises(RuntimeError):
        client.chat([{"role": "user", "content": "hi"}])

    assert flaky.completions.calls == 1
