"""DeepSeek 价格表与成本估算。

价格单位：元 / 100 万 tokens。数值以官方定价页为准，这里只是示例，
改价格只需要改 PRICING 一个地方。
"""

from __future__ import annotations

from dataclasses import dataclass

PRICING: dict[str, dict[str, float]] = {
    "deepseek-chat": {"input": 2.0, "output": 8.0},
    "deepseek-reasoner": {"input": 4.0, "output": 16.0},
}

FALLBACK_MODEL = "deepseek-chat"


@dataclass
class Usage:
    """一次调用的 token 用量。"""

    prompt_tokens: int = 0
    completion_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


def estimate_cost(model: str, usage: Usage) -> float:
    """按 token 数估算成本（元）。未知模型按 deepseek-chat 计价。"""
    price = PRICING.get(model, PRICING[FALLBACK_MODEL])
    cost = (
        usage.prompt_tokens / 1_000_000 * price["input"]
        + usage.completion_tokens / 1_000_000 * price["output"]
    )
    return round(cost, 6)


def format_cost(cost: float) -> str:
    """把成本格式化成人能读的样子。"""
    return f"{cost:.6f} 元"
