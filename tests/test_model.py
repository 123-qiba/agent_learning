import pytest
from pydantic import ValidationError

from foundation.model import SearchResult, Story


def test_story_accepts_api_payload() -> None:
    story = Story.model_validate(
        {
            "objectID": "25930214",
            "title": "Show HN: a tiny RAG demo",
            "points": 321,
            "author": "pg",
            "url": "https://example.com/rag",
        }
    )
    assert story.object_id == "25930214"
    assert story.title == "Show HN: a tiny RAG demo"
    assert story.points == 321
    assert story.author == "pg"
    assert story.url == "https://example.com/rag"


def test_story_optional_fields() -> None:
    story = Story.model_validate({"objectID": "9", "title": "Ask HN: how do you eval?"})
    assert story.author is None
    assert story.url is None
    assert story.points == 0 
    # TODO-3：没传 points 时，它应该是多少？（你给的点数默认值是什么）


def test_story_rejects_missing_title_field() -> None:
    with pytest.raises(ValidationError):
        # 少了 title —— 应该在这里抛 ValidationError
        Story.model_validate({"objectID": 10})

def test_story_rejects_missing_objectID_field() -> None:
    with pytest.raises(ValidationError):
        # 少了 title —— 应该在这里抛 ValidationError
        Story.model_validate({"title": 10})

def test_search_result_wraps_hits() -> None:
    result = SearchResult.model_validate(
        {
            "hits": [{"objectID": "1", "title": "a"}],
            "nbHits": 42,
        }
    )
    assert result.total == 42# TODO-4：total 应该是多少？hits 外面包了一层之后还拿得到 Story 吗？
    assert len(result.hits) == 1
    assert isinstance(result.hits[0], Story)
