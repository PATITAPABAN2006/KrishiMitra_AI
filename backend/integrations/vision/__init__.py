import os

from .base import RoRExtractionResult, VisionDocumentProvider, VisionProviderError
from .gemini import GeminiVisionProvider
from .mock import MockVisionProvider

__all__ = [
    "RoRExtractionResult",
    "VisionDocumentProvider",
    "VisionProviderError",
    "get_vision_provider",
]


def get_vision_provider() -> VisionDocumentProvider:
    # Reuses LLM_PROVIDER when VISION_PROVIDER isn't explicitly overridden.
    name = (os.getenv("VISION_PROVIDER") or os.getenv("LLM_PROVIDER") or "mock").strip().lower()
    if name == "gemini":
        return GeminiVisionProvider()
    return MockVisionProvider()