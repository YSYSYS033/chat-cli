"""CLI 的测试：注入假客户端，不联网。"""

from __future__ import annotations

from pathlib import Path

import pytest

from chat_cli.cli import main
from chat_cli.client import LLMClient
from fakes import FakeClient


def test_chat_prints_text_and_cost(capsys: pytest.CaptureFixture[str]) -> None:
    client = LLMClient(FakeClient(text="你好，世界", prompt_tokens=10, completion_tokens=5))

    assert main(["你好"], client=client) == 0

    out = capsys.readouterr().out
    assert "你好，世界" in out
    assert "[tokens] 输入 10 / 输出 5" in out
    assert "[cost]" in out


def test_stream_mode_prints_pieces(capsys: pytest.CaptureFixture[str]) -> None:
    client = LLMClient(FakeClient(chunks=("流", "式", "输出")))

    assert main(["你好", "--stream"], client=client) == 0

    out = capsys.readouterr().out
    assert "流式输出" in out


def test_missing_api_key_returns_error(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)

    assert main(["你好"]) == 1

    err = capsys.readouterr().err
    assert "DEEPSEEK_API_KEY" in err


def test_successful_call_writes_cost_log(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    log_file = tmp_path / "costs.jsonl"
    monkeypatch.setenv("CHAT_CLI_COST_LOG", str(log_file))
    client = LLMClient(FakeClient(text="你好", prompt_tokens=10, completion_tokens=5))

    assert main(["你好"], client=client) == 0

    assert log_file.exists()
    assert len(log_file.read_text(encoding="utf-8").splitlines()) == 1
    capsys.readouterr()


def test_costs_flag_prints_summary(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from chat_cli.cost import Usage
    from chat_cli.costlog import log_call

    log_file = tmp_path / "costs.jsonl"
    monkeypatch.setenv("CHAT_CLI_COST_LOG", str(log_file))
    log_call("deepseek-chat", Usage(100, 50), 0.0006, path=log_file)

    assert main(["--costs"]) == 0

    out = capsys.readouterr().out
    assert "累计调用 1 次" in out
    assert "累计 tokens 150" in out
