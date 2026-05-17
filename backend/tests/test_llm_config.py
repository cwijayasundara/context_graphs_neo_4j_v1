from types import SimpleNamespace

import pytest

from backend import llm


def test_build_retrieval_llm_rejects_unknown_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        llm,
        "get_settings",
        lambda: SimpleNamespace(retrieval_provider="unknown", retrieval_llm="test-model"),
    )

    with pytest.raises(RuntimeError, match="Unsupported RETRIEVAL_PROVIDER"):
        llm.build_retrieval_llm()


def test_build_retrieval_llm_requires_openai_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        llm,
        "get_settings",
        lambda: SimpleNamespace(
            retrieval_provider="openai",
            retrieval_llm="gpt-5.4-mini",
            openai_api_key=None,
        ),
    )

    with pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
        llm.build_retrieval_llm()
