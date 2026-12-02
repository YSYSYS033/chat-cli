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


# ---------- 多轮对话 ----------


def test_first_call_saves_session(capsys: pytest.CaptureFixture[str]) -> None:
    from chat_cli.session import load_session

    client = LLMClient(FakeClient(text="第一轮回答"))

    assert main(["第一个问题"], client=client) == 0

    saved = load_session()
    assert saved[1] == {"role": "user", "content": "第一个问题"}
    assert saved[2] == {"role": "assistant", "content": "第一轮回答"}
    capsys.readouterr()


def test_continue_sends_history_to_model(capsys: pytest.CaptureFixture[str]) -> None:
    fake = FakeClient(text="第二轮回答")
    client = LLMClient(fake)

    assert main(["第一个问题"], client=client) == 0
    assert main(["第二个问题", "--continue"], client=client) == 0

    sent = fake.completions.calls[-1]["messages"]
    contents = [message["content"] for message in sent]
    assert "第一个问题" in contents
    assert "第二轮回答" in contents
    assert "第二个问题" in contents
    capsys.readouterr()


def test_without_continue_history_is_not_sent(capsys: pytest.CaptureFixture[str]) -> None:
    fake = FakeClient()
    client = LLMClient(fake)

    assert main(["第一个问题"], client=client) == 0
    assert main(["第二个问题"], client=client) == 0

    sent = fake.completions.calls[-1]["messages"]
    assert [message["content"] for message in sent] == [
        "你是一个简洁的中文助手。",
        "第二个问题",
    ]
    capsys.readouterr()


def test_new_clears_history(capsys: pytest.CaptureFixture[str]) -> None:
    from chat_cli.session import load_session

    client = LLMClient(FakeClient())

    assert main(["旧对话"], client=client) == 0
    assert main(["新开始", "--new"], client=client) == 0

    saved = load_session()
    contents = [message["content"] for message in saved]
    assert "旧对话" not in contents
    assert "新开始" in contents
    capsys.readouterr()


def test_history_prints_saved_messages(capsys: pytest.CaptureFixture[str]) -> None:
    client = LLMClient(FakeClient(text="回答内容"))

    assert main(["问题内容"], client=client) == 0
    capsys.readouterr()

    assert main(["--history"]) == 0

    out = capsys.readouterr().out
    assert "问题内容" in out
    assert "回答内容" in out
