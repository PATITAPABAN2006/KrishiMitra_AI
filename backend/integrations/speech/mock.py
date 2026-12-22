import io
import math
import struct
import wave

from .base import (
    SpeechProvider,
    SpeechProviderError,
    SynthesisResult,
    TranscriptionResult,
    validate_language,
)


class MockSpeechProvider(SpeechProvider):
    """Deterministic ₹0 speech provider for local development and automated tests."""

    provider_name = "mock"

    _SAMPLE_TRANSCRIPTS = {
        "od": "ଓଡ଼ିଶା ସିଏମ୍-କିଷାନ ଯୋଜନା ପାଇଁ ମୁଁ ଯୋଗ୍ୟ କି?",
        "hi": "क्या मैं पीएम-किसान और ओडिशा सीएम-किसान योजना के लिए पात्र हूँ?",
        "en": "Am I eligible for PM-KISAN and Odisha CM-KISAN?",
    }

    def transcribe(
        self,
        audio_bytes: bytes,
        language: str = "en",
        filename: str = "audio.webm",
        content_type: str = "audio/webm",
    ) -> TranscriptionResult:
        lang = validate_language(language)
        if not audio_bytes:
            raise SpeechProviderError("Audio payload cannot be empty.")

        return TranscriptionResult(
            text=self._SAMPLE_TRANSCRIPTS[lang],
            language=lang,
            provider=self.provider_name,
            confidence=0.99,
        )

    def synthesize(self, text: str, language: str = "en") -> SynthesisResult:
        lang = validate_language(language)
        if not (text or "").strip():
            raise SpeechProviderError("Text for speech synthesis cannot be empty.")

        # Generates a real playable 16kHz mono PCM WAV chime using Python stdlib.
        buffer = io.BytesIO()
        sample_rate = 16000
        duration_seconds = 0.35
        num_samples = int(sample_rate * duration_seconds)

        with wave.open(buffer, "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            frames = bytearray()
            for idx in range(num_samples):
                freq = 440.0 if idx < num_samples // 2 else 523.25
                sample = int(8000 * math.sin(2.0 * math.pi * freq * (idx / sample_rate)))
                frames.extend(struct.pack("<h", sample))
            wav_file.writeframes(bytes(frames))

        return SynthesisResult(
            audio_bytes=buffer.getvalue(),
            content_type="audio/wav",
            language=lang,
            provider=self.provider_name,
        )