import os

from .base import LLMProvider, LLMProviderError, LLMResponse
from .gemini import GeminiLLMProvider
from .mock import MockLLMProvider


def get_llm_provider(provider_name: str | None = None) -> LLMProvider:
    selected = (provider_name or os.getenv("LLM_PROVIDER", "mock")).strip().lower()
    if selected == "mock":
        return MockLLMProvider()
    if selected == "gemini":
        return GeminiLLMProvider()
    raise LLMProviderError(f"Unknown LLM provider '{selected}'.")


__all__ = [
    "LLMProvider",
    "LLMProviderError",
    "LLMResponse",
    "MockLLMProvider",
    "GeminiLLMProvider",
    "get_llm_provider",
]   