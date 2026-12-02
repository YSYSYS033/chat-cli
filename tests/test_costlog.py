"""成本记账的测试。"""

from __future__ import annotations

from pathlib import Path

from chat_cli.cost import Usage
from chat_cli.costlog import log_call, summarize


def test_log_and_summarize(tmp_path: Path) -> None:
    log_file = tmp_path / "costs.jsonl"

    log_call("deepseek-chat", Usage(100, 50), 0.0006, path=log_file)
    log_call("deepseek-chat", Usage(200, 100), 0.0012, path=log_file)

    summary = summarize(log_file)
    assert summary["calls"] == 2
    assert summary["tokens"] == 450
    assert summary["cost"] == 0.0018


def test_summarize_missing_file(tmp_path: Path) -> None:
    summary = summarize(tmp_path / "nope.jsonl")

    assert summary == {"calls": 0, "tokens": 0, "cost": 0.0}


def test_env_override(tmp_path: Path, monkeypatch) -> None:
    """CHAT_CLI_COST_LOG 可以改日志路径（测试隔离用）。"""
    target = tmp_path / "custom.jsonl"
    monkeypatch.setenv("CHAT_CLI_COST_LOG", str(target))

    log_call("deepseek-chat", Usage(1, 1), 0.000001)

    assert target.exists()
