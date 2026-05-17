from __future__ import annotations

from typing import Any

from langchain.chat_models import init_chat_model
from langchain_openai import OpenAIEmbeddings

from backend.settings import get_settings


def build_kimi() -> Any:
    """Moonshot kimi-k2.6 via OpenAI-compatible endpoint.

    Mirrors the wiring used in the deepagents_0.6_research lab:
    https://api.moonshot.ai/v1, thinking disabled, temperature 0.6.
    """
    settings = get_settings()
    if not settings.moonshot_api_key:
        raise RuntimeError("MOONSHOT_API_KEY is required for the retrieval agent.")
    return init_chat_model(
        settings.retrieval_llm,
        model_provider="openai",
        api_key=settings.moonshot_api_key,
        base_url="https://api.moonshot.ai/v1",
        temperature=0.6,
        extra_body={"thinking": {"type": "disabled"}},
    )


def build_retrieval_llm() -> Any:
    settings = get_settings()
    provider = settings.retrieval_provider.lower()
    if provider == "moonshot":
        return build_kimi()
    if provider == "openai":
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is required for the OpenAI retrieval agent.")
        return init_chat_model(
            settings.retrieval_llm,
            model_provider="openai",
            api_key=settings.openai_api_key,
            temperature=0.6,
        )
    raise RuntimeError(f"Unsupported RETRIEVAL_PROVIDER={settings.retrieval_provider!r}.")


def build_gpt_mini() -> Any:
    """OpenAI gpt-5.4-mini for ingestion / entity extraction."""
    settings = get_settings()
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is required for the ingestion agent.")
    return init_chat_model(
        settings.ingestion_llm,
        model_provider="openai",
        api_key=settings.openai_api_key,
        temperature=0,
    )


def build_embedder() -> OpenAIEmbeddings:
    settings = get_settings()
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is required for embeddings.")
    return OpenAIEmbeddings(
        model=settings.embedding_model,
        api_key=settings.openai_api_key,
        dimensions=settings.embedding_dimensions,
    )
