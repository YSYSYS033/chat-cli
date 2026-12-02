"""会话历史：保存多轮对话，支持 --continue 续接。"""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path

DEFAULT_PATH = Path.home() / ".chat-cli-session.json"


def session_path() -> Path:
    """支持用环境变量 CHAT_CLI_SESSION 覆盖路径（测试用）。"""
    custom = os.environ.get("CHAT_CLI_SESSION")
    return Path(custom) if custom else DEFAULT_PATH


def load_session(path: Path | None = None) -> list[dict[str, str]]:
    """读历史消息；文件不存在或损坏时返回空列表。"""
    target = path or session_path()
    if not target.exists():
        return []
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    messages = data.get("messages", [])
    return [m for m in messages if isinstance(m, dict) and "role" in m and "content" in m]


def save_session(messages: list[dict[str, str]], path: Path | None = None) -> Path:
    """把消息列表写回磁盘。"""
    target = path or session_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "updated_at": datetime.now(UTC).isoformat(),
        "messages": messages,
    }
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def reset_session(path: Path | None = None) -> None:
    """清空历史。"""
    target = path or session_path()
    target.unlink(missing_ok=True)
