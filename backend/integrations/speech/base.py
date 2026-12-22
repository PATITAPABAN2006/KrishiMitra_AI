from abc import ABC, abstractmethod
from dataclasses import dataclass

SUPPORTED_LANGUAGES = ("od", "hi", "en")


class SpeechProviderError(Exception):
    """Raised when a speech provider fails or receives invalid input."""


@dataclass(frozen=True)
class TranscriptionResult:
    text: str
    language: str
    provider: str
    confidence: float | None = None


@dataclass(frozen=True)
class SynthesisResult:
    audio_bytes: bytes
    content_type: str
    language: str
    provider: str


def validate_language(language: str) -> str:
    normalized = (language or "").strip().lower()
    if normalized not in SUPPORTED_LANGUAGES:
        raise SpeechProviderError(
            f"Unsupported language '{language}'. "
            f"Supported languages: {', '.join(SUPPORTED_LANGUAGES)}."
        )
    return normalized


class SpeechProvider(ABC):
    """Common interface for Speech-to-Text (ASR) and Text-to-Speech (TTS)."""

    provider_name: str = "base"

    @abstractmethod
    def transcribe(
        self,
        audio_bytes: bytes,
        language: str = "en",
        filename: str = "audio.webm",
        content_type: str = "audio/webm",
    ) -> TranscriptionResult:
        """Convert spoken audio bytes into text."""

    @abstractmethod
    def synthesize(self, text: str, language: str = "en") -> SynthesisResult:
        """Convert text into spoken audio bytes."""