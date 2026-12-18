"""契约层：把 HN API 返回的原始 dict 校验成强类型对象。"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Story(BaseModel):
    # 允许用字段名或 alias 传值（推荐写上）
    model_config = ConfigDict(populate_by_name=True)

    # 接口里这条记录的 id 叫 objectID（驼峰）→ 用 alias 映射成 object_id
    object_id: str = Field(alias="objectID")
    title: str
    points: int = 0
    author: str | None = None          # 可能没有作者
    url: str | None = None             # Ask HN 这类帖子没有外链


class SearchResult(BaseModel):
    hits: list[Story]
    nbHits: int
    total: int = Field(alias="nbHits")
