import asyncio
from typing import Callable

import httpx
import pytest

from foundation.client import ApiClient, ApiError, RetryableApiError
from foundation.config import Settings

Handler = Callable[[httpx.Request], httpx.Response]


def make_settings(**overrides: object) -> Settings:
    defaults: dict[str, object] = {
        "api_base_url": "https://api.test/",
        "max_retries": 3,
        "timeout_seconds": 1.0,
        "retry_base_delay": 0.0,        # 退避设 0，测试不用等
    }
    defaults.update(overrides)
    return Settings(**defaults)


def make_client(handler: Handler, **overrides: object) -> ApiClient:
    return ApiClient(make_settings(**overrides), transport=httpx.MockTransport(handler))


def test_get_json_returns_parsed_body() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url).startswith("https://api.test/search")
        return httpx.Response(200, json={"hits": [{"title": "a"}]})

    async def run() -> object:
        async with make_client(handler) as client:
            return await client.get_json("search", params={"query": "rag"})

    assert asyncio.run(run()) == {"hits": [{"title": "a"}]}


def test_404_raises_api_error_without_retry() -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(404, json={"message": "Not Found"})

    async def run() -> object:
        async with make_client(handler) as client:
            return await client.get_json("search")

    with pytest.raises(ApiError):
        asyncio.run(run())
    assert len(calls) == 1


def test_retries_on_500_then_succeeds() -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if len(calls) < 3:                               # 前两次失败
            return httpx.Response(500, text="boom")
        return httpx.Response(200, json={"ok": True})    # 第三次成功

    async def run() -> object:
        async with make_client(handler) as client:
            return await client.get_json("search")

    assert asyncio.run(run()) == {"ok": True}
    assert len(calls) == 3


def test_429_is_retried_then_succeeds() -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if len(calls) < 3:
            # 429 通常带 Retry-After 头（这里仅作仿真，客户端暂未解析它）
            return httpx.Response(429, json={"message": "Too Many Requests"}, headers={"Retry-After": "1"})
        return httpx.Response(200, json={"ok": True})

    async def run() -> object:
        async with make_client(handler) as client:
            return await client.get_json("search")

    assert asyncio.run(run()) == {"ok": True}
    assert len(calls) == 3        # 429、429、200：共试 3 次才成功


def test_gives_up_after_max_retries() -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(503, text="unavailable")

    async def run() -> object:
        async with make_client(handler, max_retries=2) as client:
            return await client.get_json("search")

    with pytest.raises(RetryableApiError):
        asyncio.run(run())
    assert len(calls) == 2
