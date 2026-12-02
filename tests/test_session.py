"""会话历史的测试。"""

from __future__ import annotations

from pathlib import Path

from chat_cli.session import load_session, reset_session, save_session


def test_save_then_load(tmp_path: Path) -> None:
    path = tmp_path / "s.json"
    messages = [
        {"role": "system", "content": "你是助手"},
        {"role": "user", "content": "你好"},
        {"role": "assistant", "content": "你好呀"},
    ]

    save_session(messages, path)

    assert load_session(path) == messages


def test_missing_file_returns_empty(tmp_path: Path) -> None:
    assert load_session(tmp_path / "nope.json") == []


def test_corrupt_file_returns_empty(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text("{not json", encoding="utf-8")

    assert load_session(path) == []


def test_reset_removes_file(tmp_path: Path) -> None:
    path = tmp_path / "s.json"
    save_session([{"role": "user", "content": "x"}], path)

    reset_session(path)

    assert not path.exists()
