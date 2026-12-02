"""测试全局配置：把会话文件和成本日志重定向到临时目录，避免污染用户目录。"""

from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def isolate_state(tmp_path, monkeypatch):
    monkeypatch.setenv("CHAT_CLI_SESSION", str(tmp_path / "session.json"))
    monkeypatch.setenv("CHAT_CLI_COST_LOG", str(tmp_path / "costs.jsonl"))
    yield
