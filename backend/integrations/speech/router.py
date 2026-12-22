import asyncio
import io
import os
import re

import edge_tts
from cartesia import Cartesia
from groq import Groq

from .base import (
    SpeechProvider,
    SpeechProviderError,
    SynthesisResult,
    TranscriptionResult,
    validate_language,
)

# Map KrishiMitra's internal 'od' code to ISO / Cartesia 'or'.
_LANG_TO_ISO = {
    "od": "or",
    "hi": "hi",
    "en": "en",
}

# Free unlimited Microsoft Edge neural voices used for Hindi & English to conserve Cartesia credits.
_EDGE_TTS_VOICES = {
    "hi": "hi-IN-SwaraNeural",
    "en": "en-IN-NeerjaNeural",
}


def detect_script_language(text: str, fallback: str = "en") -> str:
    """Detect 'or', 'hi', or 'en' from Unicode script ranges for accurate TTS routing."""
    if re.search(r"[\u0B00-\u0B7F]", text):
        return "or"
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"
    return _LANG_TO_ISO.get(fallback, "en")


def _extract_audio_bytes(audio_response) -> bytes:
    """Safely extract bytes across Cartesia SDK response formats."""
    if isinstance(audio_response, (bytes, bytearray)):
        return bytes(audio_response)
    if hasattr(audio_response, "iter_bytes"):
        return b"".join(audio_response.iter_bytes())
    if hasattr(audio_response, "read"):
        return audio_response.read()
    return b"".join(chunk for chunk in audio_response if chunk)


class SmartSpeechRouter(SpeechProvider):
    """
    Cost-optimized speech router for KrishiMitra AI:
      - STT (all languages): Groq Whisper (whisper-large-v3, temperature=0.0)
      - TTS (Odia 'or'):     Cartesia sonic-3.6 (Sarthak natural voice)
      - TTS (Hindi/English): edge-tts neural voices (saves Cartesia free credits)
    """

    provider_name = "router"

    def __init__(self) -> None:
        self.groq_api_key = os.getenv("GROQ_API_KEY", "").strip()
        self.groq_model = os.getenv("GROQ_WHISPER_MODEL", "whisper-large-v3").strip()
        self.cartesia_api_key = os.getenv("CARTESIA_API_KEY", "").strip()
        self.cartesia_voice_id = os.getenv("CARTESIA_VOICE_ID", "").strip()
        self.cartesia_model = os.getenv("CARTESIA_MODEL_ID", "sonic-3.6").strip()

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

        if not self.groq_api_key:
            raise SpeechProviderError(
                "GROQ_API_KEY is not configured. Set it in backend/.env or use SPEECH_PROVIDER=mock."
            )

        audio_buffer = io.BytesIO(audio_bytes)
        audio_buffer.name = filename

        try:
            client = Groq(api_key=self.groq_api_key)
            # Do NOT force language='or' on Whisper — letting Whisper auto-decode spoken Odia
            # at temperature=0.0 avoids broken tokens and yields cleaner phonetic transcripts.
            kwargs = {
                "file": audio_buffer,
                "model": self.groq_model,
                "temperature": 0.0,
            }
            if lang in ("hi", "en"):
                kwargs["language"] = lang

            transcription = client.audio.transcriptions.create(**kwargs)
            transcript = (transcription.text or "").strip()
        except Exception as exc:
            raise SpeechProviderError(
                "Speech-to-text request to Groq Whisper failed. Please try again."
            ) from exc

        if not transcript:
            raise SpeechProviderError("No speech was detected in the audio.")

        return TranscriptionResult(
            text=transcript,
            language=lang,
            provider="groq-whisper",
        )

    def _synthesize_odia_cartesia(self, text: str) -> SynthesisResult:
        if not self.cartesia_api_key or not self.cartesia_voice_id:
            raise SpeechProviderError(
                "CARTESIA_API_KEY and CARTESIA_VOICE_ID must be set in backend/.env "
                "for Odia TTS, or use SPEECH_PROVIDER=mock."
            )

        try:
            client = Cartesia(api_key=self.cartesia_api_key)
            audio = client.tts.generate(
                model_id=self.cartesia_model,
                transcript=text,
                voice=self.cartesia_voice_id,
                language="or",
                output_format={
                    "container": "wav",
                    "encoding": "pcm_s16le",
                    "sample_rate": 24000,
                },
            )
            audio_bytes = _extract_audio_bytes(audio)
        except Exception as exc:
            raise SpeechProviderError(
                "Odia text-to-speech request to Cartesia failed. Please try again."
            ) from exc

        if not audio_bytes:
            raise SpeechProviderError("Cartesia returned empty audio.")

        return SynthesisResult(
            audio_bytes=audio_bytes,
            content_type="audio/wav",
            language="od",
            provider="cartesia",
        )

    async def _synthesize_edge_async(self, text: str, voice: str) -> bytes:
        communicate = edge_tts.Communicate(text, voice)
        audio_chunks: list[bytes] = []
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_chunks.append(chunk["data"])
        return b"".join(audio_chunks)

    def _synthesize_edge_tts(self, text: str, iso_lang: str) -> SynthesisResult:
        voice = _EDGE_TTS_VOICES.get(iso_lang, _EDGE_TTS_VOICES["en"])
        try:
            audio_bytes = asyncio.run(self._synthesize_edge_async(text, voice))
        except Exception as exc:
            raise SpeechProviderError(
                f"Text-to-speech request to edge-tts failed ({voice}). Please try again."
            ) from exc

        if not audio_bytes:
            raise SpeechProviderError("edge-tts returned empty audio.")

        internal_lang = "hi" if iso_lang == "hi" else "en"
        return SynthesisResult(
            audio_bytes=audio_bytes,
            content_type="audio/mpeg",
            language=internal_lang,
            provider="edge-tts",
        )

    def synthesize(self, text: str, language: str = "en") -> SynthesisResult:
        lang = validate_language(language)
        cleaned_text = (text or "").strip()
        if not cleaned_text:
            raise SpeechProviderError("Text for speech synthesis cannot be empty.")

        detected_iso = detect_script_language(cleaned_text, fallback=lang)
        if detected_iso == "or":
            return self._synthesize_odia_cartesia(cleaned_text)
        return self._synthesize_edge_tts(cleaned_text, detected_iso)