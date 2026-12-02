"""成本记账：每次调用追加一行 JSON，方便月底算总账。"""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path

from chat_cli.cost import Usage

DEFAULT_LOG = Path.home() / ".chat-cli-costs.jsonl"


def log_path() -> Path:
    """支持用环境变量 CHAT_CLI_COST_LOG 覆盖路径（测试用）。"""
    custom = os.environ.get("CHAT_CLI_COST_LOG")
    return Path(custom) if custom else DEFAULT_LOG


def log_call(
    model: str,
    usage: Usage,
    cost: float,
    path: Path | None = None,
) -> Path:
    """追加一条调用记录，返回日志路径。"""
    target = path or log_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "time": datetime.now(UTC).isoformat(),
        "model": model,
        "prompt_tokens": usage.prompt_tokens,
        "completion_tokens": usage.completion_tokens,
        "cost": cost,
    }
    with target.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    return target


def summarize(path: Path | None = None) -> dict[str, float]:
    """汇总历史记录：调用次数、总 token、总成本。"""
    target = path or log_path()
    if not target.exists():
        return {"calls": 0, "tokens": 0, "cost": 0.0}

    calls = 0
    tokens = 0
    cost = 0.0
    for line in target.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        calls += 1
        tokens += item["prompt_tokens"] + item["completion_tokens"]
        cost += item["cost"]

    return {"calls": calls, "tokens": tokens, "cost": round(cost, 6)}
