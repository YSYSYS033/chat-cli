"""成本计算的测试（纯逻辑，不需要网络）。"""

from __future__ import annotations

from chat_cli.cost import Usage, estimate_cost, format_cost


def test_total_tokens() -> None:
    usage = Usage(prompt_tokens=120, completion_tokens=80)

    assert usage.total_tokens == 200


def test_cost_for_deepseek_chat() -> None:
    """输入 100 万 token 按 2 元、输出 100 万按 8 元计。"""
    usage = Usage(prompt_tokens=1_000_000, completion_tokens=1_000_000)

    assert estimate_cost("deepseek-chat", usage) == 10.0


def test_cost_scales_linearly() -> None:
    small = estimate_cost("deepseek-chat", Usage(1000, 500))
    big = estimate_cost("deepseek-chat", Usage(2000, 1000))

    assert big == round(small * 2, 6)


def test_unknown_model_falls_back_to_chat_pricing() -> None:
    usage = Usage(prompt_tokens=1_000_000, completion_tokens=0)

    assert estimate_cost("some-unknown-model", usage) == estimate_cost("deepseek-chat", usage)


def test_reasoner_is_more_expensive() -> None:
    usage = Usage(prompt_tokens=1_000_000, completion_tokens=0)

    assert estimate_cost("deepseek-reasoner", usage) > estimate_cost("deepseek-chat", usage)


def test_format_cost() -> None:
    assert format_cost(0.000123) == "0.000123 元"
