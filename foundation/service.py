"""服务层：编排「查哪些关键词、怎么并发、单个失败怎么办」。"""

from __future__ import annotations

import asyncio

from pydantic import ValidationError

from .client import ApiClient, ApiError
from .model import SearchResult


async def search_stories(topic: str, client: ApiClient, hits_per_page: int = 20) -> SearchResult:
    raw = await client.get_json(
        "search",
        params={"query": topic, "tags": "story", "hitsPerPage": hits_per_page},
    )
    return SearchResult.model_validate(raw)


async def search_many(
    topics: list[str], client: ApiClient, hits_per_page: int = 20
) -> dict[str, SearchResult | str]:
    """并发查询多个关键词；单个关键词失败只留错误文本，不影响其他关键词。"""
    semaphore = asyncio.Semaphore(client.settings.concurrency)

    async def one(topic: str) -> tuple[str, SearchResult | str]:
        async with semaphore:                      # 同时在飞的请求最多 concurrency 个
            try:
                return topic, await search_stories(topic, client, hits_per_page)
            except (ApiError, ValidationError) as exc:
                return topic, str(exc)

    pairs = await asyncio.gather(*(one(topic) for topic in topics))
    return dict(pairs)
