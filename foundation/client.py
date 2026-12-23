"""客户端层：只管发请求、超时重试、错误分类；不解析业务字段。"""

from __future__ import annotations

import asyncio
from typing import Any

import httpx

from .config import Settings

# 这些状态码属于「服务端暂时不行」，值得再试一次
RETRYABLE_STATUS = frozenset({429, 500, 502, 503, 504})


class ApiError(RuntimeError):
    """不可恢复的错误（404、其他 4xx、连接失败）。"""


class RetryableApiError(ApiError):
    """重试 max_retries 次后仍然失败。"""


class ApiClient:
    def __init__(self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._settings = settings
        self._client = httpx.AsyncClient(
            base_url=settings.api_base_url,
            timeout=settings.timeout_seconds,
            transport=transport,          # 平时 None 走真网络；测试传 MockTransport
        )

    @property
    def settings(self) -> Settings:
        return self._settings

    async def __aenter__(self) -> "ApiClient":
        return self

    async def __aexit__(self, *exc_info: object) -> None:
        await self._client.aclose()

    async def get_json(self, path: str, params: dict[str, Any] | None = None) -> Any:
        last_error: Exception | None = None
        for attempt in range(1, self._settings.max_retries + 1):
            try:
                response = await self._client.get(path, params=params)
            except httpx.TimeoutException as exc:
                # 超时算「可重试」：记下错误，不 raise
                last_error = exc
            except httpx.HTTPError as exc:
                # 连接失败/协议错这类不可恢复
                raise ApiError(f"网络错误：{exc}") from exc
            else:
                if response.status_code == 200:
                    return response.json()
                if response.status_code == 404:
                    raise ApiError(f"资源不存在：{path}")
                if response.status_code in RETRYABLE_STATUS:
                    last_error = RetryableApiError(f"HTTP {response.status_code}")
                else:
                    raise ApiError(f"HTTP {response.status_code}: {response.text[:200]}")

            # 还有下一次才等待：指数退避 0.5 → 1.0 → 2.0 秒
            if attempt < self._settings.max_retries:
                await asyncio.sleep(self._settings.retry_base_delay * 2 ** (attempt - 1))

        raise RetryableApiError(f"重试 {self._settings.max_retries} 次仍失败：{last_error}")
