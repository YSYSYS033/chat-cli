"""调用错误的翻译与重试判断。

SDK 抛出的异常对新手不友好（一长串英文堆栈），这里统一翻译成中文提示。
"""

from __future__ import annotations

from openai import APIConnectionError, APITimeoutError, RateLimitError

FRIENDLY = {
    401: "API Key 无效或已过期，请检查环境变量 DEEPSEEK_API_KEY",
    402: "账户余额不足，请到 DeepSeek 平台充值",
    429: "请求太频繁被限流，稍后会自动重试",
}


def friendly_error(exc: Exception) -> str:
    """把异常翻译成一句人话。"""
    status = getattr(exc, "status_code", None)
    if status in FRIENDLY:
        return FRIENDLY[status]
    if isinstance(exc, RateLimitError):
        return FRIENDLY[429]
    if isinstance(exc, APITimeoutError):
        return "请求超时，请检查网络或稍后重试"
    if isinstance(exc, APIConnectionError):
        return "网络连接失败，请检查网络后重试"
    return f"调用失败：{exc}"


def is_retryable(exc: Exception) -> bool:
    """判断这个错误重试有没有意义。"""
    if isinstance(exc, (APITimeoutError, APIConnectionError, RateLimitError)):
        return True
    status = getattr(exc, "status_code", None)
    return isinstance(status, int) and status >= 500
