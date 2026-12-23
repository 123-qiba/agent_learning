"""入口层：只做参数解析、调用服务层、打印结果；不写任何业务细节。"""

from __future__ import annotations

import argparse
import asyncio
import sys

from .client import ApiClient
from .config import get_settings
from .model import SearchResult
from .service import search_many


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="foundation", description="并发查询多个关键词的 Hacker News 热门内容")
    parser.add_argument("-q", "--topic", dest="topics", nargs="+", required=True, help="一个或多个关键词，如 RAG vLLM")
    parser.add_argument("-n", "--top", type=int, default=5, help="每个关键词输出前 N 条（默认 5）")
    parser.add_argument("-p", "--per-page", type=int, default=20, help="每个关键词向接口取多少条（默认 20）")
    return parser


def format_result(topic: str, result: SearchResult, top: int) -> str:
    lines = [f"# {topic}  命中 {result.total} 条，取前 {min(top, len(result.hits))} 条"]
    for index, story in enumerate(result.hits[:top], start=1):
        url = story.url or f"https://news.ycombinator.com/item?id={story.object_id}"
        lines.append(f"  {index:>2}. {story.title:<52} ★{story.points:>5}  {url}")
    return "\n".join(lines)


async def amain(topics: list[str], top: int, per_page: int) -> int:
    settings = get_settings()
    async with ApiClient(settings) as client:
        results = await search_many(topics, client, hits_per_page=per_page)

    exit_code = 0
    for topic in topics:
        value = results[topic]
        if isinstance(value, str):
            print(f"# {topic}  查询失败：{value}", file=sys.stderr)
            exit_code = 1
        else:
            print(format_result(topic, value, top))
    return exit_code


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return asyncio.run(amain(args.topics, args.top, args.per_page))


if __name__ == "__main__":
    sys.exit(main())
