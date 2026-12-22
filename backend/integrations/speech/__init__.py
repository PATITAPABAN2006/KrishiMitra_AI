import os

from .base import (
    SUPPORTED_LANGUAGES,
    SpeechProvider,
    SpeechProviderError,
    SynthesisResult,
    TranscriptionResult,
)
from .mock import MockSpeechProvider
from .router import SmartSpeechRouter


def get_speech_provider(provider_name: str | None = None) -> SpeechProvider:
    selected = (provider_name or os.getenv("SPEECH_PROVIDER", "mock")).strip().lower()
    if selected == "mock":
        return MockSpeechProvider()
    if selected in ("router", "live"):
        return SmartSpeechRouter()
    raise SpeechProviderError(f"Unknown speech provider '{selected}'.")


__all__ = [
    "SUPPORTED_LANGUAGES",
    "SpeechProvider",
    "SpeechProviderError",
    "SynthesisResult",
    "TranscriptionResult",
    "MockSpeechProvider",
    "SmartSpeechRouter",
    "get_speech_provider",
]