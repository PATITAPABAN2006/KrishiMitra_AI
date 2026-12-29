import asyncio
import io
import logging
import os
import re

import edge_tts
from cartesia import Cartesia
from google import genai
from google.genai import types
from groq import Groq

from .base import (
    SpeechProvider,
    SpeechProviderError,
    SynthesisResult,
    TranscriptionResult,
    validate_language,
)

logger = logging.getLogger(__name__)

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

_ODIA_STT_FALLBACK_MODELS = (
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
)

_ODIA_STT_PROMPT = (
    "Transcribe this spoken Odia audio accurately in natural Odia script (ଓଡ଼ିଆ). "
    "Output ONLY the exact words spoken (keep acronyms like PM-KISAN, CM-KISAN, PMFBY, e-KYC, DBT if spoken). "
    "Do NOT translate, do NOT reply, do NOT use Bengali, Devanagari, or Urdu script, and do NOT add quotes."
)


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


def _normalize_audio_mime(content_type: str, filename: str) -> str:
    cleaned = (content_type or "").split(";", 1)[0].strip().lower()
    if cleaned == "video/webm":
        return "audio/webm"
    if cleaned.startswith("audio/"):
        return cleaned
    ext = (filename or "").lower()
    if ext.endswith(".wav"):
        return "audio/wav"
    if ext.endswith(".mp3"):
        return "audio/mpeg"
    if ext.endswith(".ogg"):
        return "audio/ogg"
    if ext.endswith(".m4a") or ext.endswith(".mp4"):
        return "audio/mp4"
    return "audio/webm"


class SmartSpeechRouter(SpeechProvider):
    """
    Cost-optimized multilingual speech router for KrishiMitra AI:
      - STT (Odia 'od'):       Gemini native audio (real Odia script) -> fallback Groq Whisper
      - STT (Hindi/English):   Groq Whisper (whisper-large-v3, temperature=0.0)
      - TTS (Odia 'or'):       Cartesia sonic-3.6 (Sarthak natural voice)
      - TTS (Hindi/English):   edge-tts neural voices (saves Cartesia free credits)
    """

    provider_name = "router"

    def __init__(self) -> None:
        self.groq_api_key = os.getenv("GROQ_API_KEY", "").strip()
        self.groq_model = os.getenv("GROQ_WHISPER_MODEL", "whisper-large-v3").strip()
        self.gemini_api_key = os.getenv("GEMINI_API_KEY", "").strip()
        self.gemini_stt_models = list(
            dict.fromkeys(
                [
                    (os.getenv("GEMINI_STT_MODEL") or "gemini-3.5-flash").strip(),
                    *_ODIA_STT_FALLBACK_MODELS,
                ]
            )
        )
        self.cartesia_api_key = os.getenv("CARTESIA_API_KEY", "").strip()
        self.cartesia_voice_id = os.getenv("CARTESIA_VOICE_ID", "").strip()
        self.cartesia_model = os.getenv("CARTESIA_MODEL_ID", "sonic-3.6").strip()

    def _transcribe_odia_gemini(
        self,
        audio_bytes: bytes,
        filename: str,
        content_type: str,
    ) -> TranscriptionResult:
        mime_type = _normalize_audio_mime(content_type, filename)
        client = genai.Client(
            api_key=self.gemini_api_key,
            http_options=types.HttpOptions(timeout=20000),
        )
        last_exc: Exception | None = None

        for model_name in self.gemini_stt_models:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=[
                        types.Part.from_bytes(data=audio_bytes, mime_type=mime_type),
                        types.Part.from_text(text=_ODIA_STT_PROMPT),
                    ],
                    config=types.GenerateContentConfig(
                        temperature=0.0,
                        max_output_tokens=256,
                    ),
                )
                transcript = (response.text or "").strip().strip('"').strip("'")
                if transcript:
                    return TranscriptionResult(
                        text=transcript,
                        language="od",
                        provider="gemini-audio",
                    )
            except Exception as exc:
                last_exc = exc
                logger.warning("Gemini Odia STT failed on model=%s: %s", model_name, exc)

        raise SpeechProviderError("Gemini Odia transcription failed.") from last_exc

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

        # Prefer Gemini native audio for Odia so transcripts appear in real Odia script.
        if lang == "od" and self.gemini_api_key:
            try:
                return self._transcribe_odia_gemini(audio_bytes, filename, content_type)
            except SpeechProviderError as exc:
                logger.warning("Falling back to Groq Whisper for Odia STT: %s", exc)

        if not self.groq_api_key:
            raise SpeechProviderError(
                "GROQ_API_KEY is not configured. Set it in backend/.env or use SPEECH_PROVIDER=mock."
            )

        audio_buffer = io.BytesIO(audio_bytes)
        audio_buffer.name = filename

        try:
            client = Groq(api_key=self.groq_api_key)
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
            logger.warning("Cartesia Odia TTS failed: %s", exc)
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
            logger.warning("edge-tts failed (%s): %s", voice, exc)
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