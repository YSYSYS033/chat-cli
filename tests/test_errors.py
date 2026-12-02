"""错误翻译与重试判断的测试。"""

from __future__ import annotations

from chat_cli.errors import friendly_error, is_retryable


class FakeAPIError(Exception):
    """模拟带 HTTP 状态码的 SDK 异常。"""

    def __init__(self, status_code: int) -> None:
        super().__init__(f"status {status_code}")
        self.status_code = status_code


def test_401_maps_to_key_hint() -> None:
    assert "API Key" in friendly_error(FakeAPIError(401))


def test_402_maps_to_balance_hint() -> None:
    assert "余额" in friendly_error(FakeAPIError(402))


def test_429_maps_to_rate_limit_hint() -> None:
    assert "限流" in friendly_error(FakeAPIError(429))


def test_unknown_error_falls_back() -> None:
    message = friendly_error(ValueError("boom"))

    assert "boom" in message


def test_5xx_is_retryable() -> None:
    assert is_retryable(FakeAPIError(500)) is True
    assert is_retryable(FakeAPIError(503)) is True


def test_4xx_is_not_retryable() -> None:
    assert is_retryable(FakeAPIError(400)) is False
    assert is_retryable(FakeAPIError(401)) is False
