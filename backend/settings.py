from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    moonshot_api_key: str | None = None
    openai_api_key: str | None = None
    langsmith_api_key: str | None = None

    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "lennygraph"
    neo4j_database: str = "neo4j"

    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536

    retrieval_llm: str = "kimi-k2.6"
    retrieval_provider: str = "moonshot"
    ingestion_llm: str = "gpt-5.4-mini"

    host: str = "0.0.0.0"
    port: int = 8000

    project_root: Path = Field(default=PROJECT_ROOT)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
