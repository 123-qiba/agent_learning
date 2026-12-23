import asyncio

import httpx

from foundation.client import ApiClient
from foundation.config import Settings
from foundation.model import SearchResult, Story
from foundation.service import search_many, search_stories


def story_payload(object_id: str, title: str, points: int = 10) -> dict:
    return {
        "objectID": object_id,
        "title": title,
        "points": points,
        "author": "pg",
        "url": f"https://example.com/{object_id}",
    }


def make_client(handler, **overrides: object) -> ApiClient:
    defaults: dict[str, object] = {
        "api_base_url": "https://api.test/",
        "retry_base_delay": 0.0,
    }
    defaults.update(overrides)
    return ApiClient(Settings(**defaults), transport=httpx.MockTransport(handler))


def test_search_stories_parses_hits() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url).startswith("https://api.test/search")
        assert request.url.params["query"] == "RAG"
        assert request.url.params["tags"] == "story"
        return httpx.Response(
            200,
            json={
                "hits": [
                    story_payload("1", "RAG intro", 100),
                    story_payload("2", "RAG eval", 50),
                ],
                "nbHits": 2,
            },
        )

    async def run() -> SearchResult:
        async with make_client(handler) as client:
            return await search_stories("RAG", client, hits_per_page=20)

    result = asyncio.run(run())
    assert result.total == 2
    assert [story.title for story in result.hits] == ["RAG intro", "RAG eval"]
    assert isinstance(result.hits[0], Story)


def test_search_many_isolates_failures() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        query = request.url.params["query"]
        if query == "bad":
            return httpx.Response(404, json={"message": "Not Found"})
        return httpx.Response(200, json={"hits": [story_payload("1", query)], "nbHits": 1})

    async def run() -> dict[str, SearchResult | str]:
        async with make_client(handler) as client:
            return await search_many(["good", "bad"], client)

    result = asyncio.run(run())
    good = result["good"]
    assert isinstance(good, SearchResult)
    assert good.hits[0].title == "good"
    assert isinstance(result["bad"], str)


def test_search_many_respects_concurrency_limit() -> None:
    state = {"current": 0, "max_seen": 0}

    async def handler(request: httpx.Request) -> httpx.Response:
        state["current"] += 1
        state["max_seen"] = max(state["max_seen"], state["current"])
        await asyncio.sleep(0.01)
        state["current"] -= 1
        return httpx.Response(200, json={"hits": [story_payload("1", "x")], "nbHits": 1})

    async def run() -> dict[str, SearchResult | str]:
        async with make_client(handler, concurrency=2) as client:
            return await search_many(["a", "b", "c", "d", "e"], client)

    result = asyncio.run(run())
    assert len(result) == 5
    assert state["max_seen"] == 2          # 同时在飞的请求不超过 Semaphore 上限
