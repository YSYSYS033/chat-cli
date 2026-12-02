"""chat-cli 命令行入口。"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from chat_cli.client import LLMClient, build_client
from chat_cli.cost import estimate_cost, format_cost
from chat_cli.costlog import log_call, summarize
from chat_cli.errors import friendly_error


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="chat-cli",
        description="调用 DeepSeek 模型，支持流式输出与成本统计。",
    )
    parser.add_argument("prompt", nargs="?", help="要问的问题")
    parser.add_argument("-m", "--model", default="deepseek-chat", help="模型名")
    parser.add_argument(
        "-s",
        "--system",
        default="你是一个简洁的中文助手。",
        help="系统提示词",
    )
    parser.add_argument("--stream", action="store_true", help="逐字流式输出")
    parser.add_argument("--retries", type=int, default=2, help="可重试错误的重试次数")
    parser.add_argument("--costs", action="store_true", help="只打印历史成本汇总")
    return parser


def main(argv: Sequence[str] | None = None, client: LLMClient | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.costs:
        summary = summarize()
        print(f"累计调用 {summary['calls']} 次")
        print(f"累计 tokens {summary['tokens']}")
        print(f"累计成本 {format_cost(summary['cost'])}")
        return 0

    if not args.prompt:
        print("错误：请提供要问的问题，或用 --costs 查看成本", file=sys.stderr)
        return 1

    messages = [
        {"role": "system", "content": args.system},
        {"role": "user", "content": args.prompt},
    ]

    if client is None:
        try:
            client = LLMClient(build_client(), model=args.model, retries=args.retries)
        except RuntimeError as exc:
            print(f"错误：{exc}", file=sys.stderr)
            return 1

    try:
        if args.stream:
            for piece in client.stream(messages):
                print(piece, end="", flush=True)
            print()
            print("[提示] 流式模式默认拿不到 usage，成本请用非流式模式统计")
            return 0

        result = client.chat(messages)
    except Exception as exc:  # noqa: BLE001  统一翻译成友好提示
        print(f"错误：{friendly_error(exc)}", file=sys.stderr)
        return 1

    print(result.text)

    cost = estimate_cost(args.model, result.usage)
    usage = result.usage
    print(
        f"\n[tokens] 输入 {usage.prompt_tokens} / 输出 {usage.completion_tokens}"
        f" / 合计 {usage.total_tokens}"
    )
    print(f"[cost] {format_cost(cost)}")

    log_call(args.model, usage, cost)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
