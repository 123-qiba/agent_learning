"""配置层：所有可调参数都从 .env 或环境变量里来，代码里不写死数字和密钥。"""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """字段名小写；环境变量名大写（API_BASE_URL -> api_base_url）。"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # TODO：对照 .env.example 补上 5 个字段（名字和类型见下，默认值照 .env.example 抄）
    api_base_url: str = "https://hn.algolia.com/api/v1/"
    timeout_seconds: float = 10
    max_retries: int = 3
    concurrency: int = 5
    retry_base_delay: float = 0.5


def get_settings() -> Settings:
    return Settings()
