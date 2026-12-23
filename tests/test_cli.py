from foundation.cli import build_parser, format_result
from foundation.model import SearchResult


def test_build_parser_collects_topics() -> None:
    args = build_parser().parse_args(["-q", "RAG", "vLLM", "-n", "3"])
    assert args.topics == ["RAG", "vLLM"]
    assert args.top == 3
    assert args.per_page == 20


def test_format_result_lists_title_points_and_url() -> None:
    result = SearchResult.model_validate(
        {
            "hits": [
                {
                    "objectID": "1",
                    "title": "RAG intro",
                    "points": 100,
                    "url": "https://example.com/rag",
                }
            ],
            "nbHits": 2,
        }
    )
    text = format_result("RAG", result, 5)
    assert "命中 2 条" in text
    assert "RAG intro" in text
    assert "https://example.com/rag" in text
    assert "★  100" in text


def test_format_result_falls_back_to_hn_link_when_url_missing() -> None:
    result = SearchResult.model_validate(
        {"hits": [{"objectID": "42", "title": "Ask HN: how do you eval?"}], "nbHits": 1}
    )
    text = format_result("Ask HN", result, 5)
    assert "https://news.ycombinator.com/item?id=42" in text
