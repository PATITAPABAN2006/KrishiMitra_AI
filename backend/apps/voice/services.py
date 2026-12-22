import time
from dataclasses import dataclass

from apps.common.pii_guard import PIICheckResult, scan_and_redact_pii
from integrations.speech import (
    SUPPORTED_LANGUAGES,
    SpeechProviderError,
    SynthesisResult,
    get_speech_provider,
)

from .models import VoiceInteraction


class VoicePIIBlockedError(Exception):
    """Raised when sensitive PII is detected in outbound TTS text."""

    def __init__(self, pii_result: PIICheckResult) -> None:
        self.pii_result = pii_result
        super().__init__(pii_result.warning_message or "Sensitive information detected.")


@dataclass(frozen=True)
class TranscribeOutcome:
    interaction: VoiceInteraction
    transcript: str
    language: str
    provider: str
    duration_ms: int
    pii_result: PIICheckResult


@dataclass(frozen=True)
class SynthesizeOutcome:
    interaction: VoiceInteraction
    synthesis: SynthesisResult
    duration_ms: int


def resolve_user_language(user, requested_language: str | None) -> str:
    if requested_language in SUPPORTED_LANGUAGES:
        return requested_language
    profile = getattr(user, "farmer_profile", None)
    preferred = (getattr(profile, "preferred_language", "") or "").strip().lower()
    if preferred in SUPPORTED_LANGUAGES:
        return preferred
    return "en"


def transcribe_audio(*, user, audio_file, language: str | None = None) -> TranscribeOutcome:
    resolved_lang = resolve_user_language(user, language)
    audio_bytes = audio_file.read()
    filename = getattr(audio_file, "name", "audio.webm") or "audio.webm"
    content_type = (getattr(audio_file, "content_type", "audio/webm") or "audio/webm").split(";", 1)[0].strip()

    provider = get_speech_provider()
    started = time.monotonic()

    try:
        result = provider.transcribe(
            audio_bytes=audio_bytes,
            language=resolved_lang,
            filename=filename,
            content_type=content_type,
        )
    except SpeechProviderError as exc:
        duration_ms = int((time.monotonic() - started) * 1000)
        VoiceInteraction.objects.create(
            user=user,
            direction=VoiceInteraction.Direction.ASR,
            language=resolved_lang,
            provider=provider.provider_name,
            audio_filename=filename[:255],
            audio_content_type=content_type[:100],
            audio_size_bytes=len(audio_bytes),
            duration_ms=duration_ms,
            status=VoiceInteraction.Status.FAILED,
            error_message=str(exc)[:255],
        )
        raise

    duration_ms = int((time.monotonic() - started) * 1000)
    pii_result = scan_and_redact_pii(result.text, language=resolved_lang)

    interaction = VoiceInteraction.objects.create(
        user=user,
        direction=VoiceInteraction.Direction.ASR,
        language=result.language,
        provider=result.provider,
        audio_filename=filename[:255],
        audio_content_type=content_type[:100],
        audio_size_bytes=len(audio_bytes),
        sanitized_text=pii_result.sanitized_text,
        pii_detected=pii_result.detected,
        pii_types=list(pii_result.types),
        duration_ms=duration_ms,
        status=VoiceInteraction.Status.SUCCESS,
    )

    return TranscribeOutcome(
        interaction=interaction,
        transcript=pii_result.sanitized_text,
        language=result.language,
        provider=result.provider,
        duration_ms=duration_ms,
        pii_result=pii_result,
    )


def synthesize_speech(*, user, text: str, language: str | None = None) -> SynthesizeOutcome:
    resolved_lang = resolve_user_language(user, language)
    pii_result = scan_and_redact_pii(text, language=resolved_lang)

    if pii_result.detected:
        VoiceInteraction.objects.create(
            user=user,
            direction=VoiceInteraction.Direction.TTS,
            language=resolved_lang,
            provider="pii-guard",
            sanitized_text=pii_result.sanitized_text,
            pii_detected=True,
            pii_types=list(pii_result.types),
            duration_ms=0,
            status=VoiceInteraction.Status.FAILED,
            error_message="Blocked outbound TTS containing sensitive PII.",
        )
        raise VoicePIIBlockedError(pii_result)

    provider = get_speech_provider()
    started = time.monotonic()

    try:
        result = provider.synthesize(text=pii_result.sanitized_text, language=resolved_lang)
    except SpeechProviderError as exc:
        duration_ms = int((time.monotonic() - started) * 1000)
        VoiceInteraction.objects.create(
            user=user,
            direction=VoiceInteraction.Direction.TTS,
            language=resolved_lang,
            provider=provider.provider_name,
            sanitized_text=pii_result.sanitized_text,
            duration_ms=duration_ms,
            status=VoiceInteraction.Status.FAILED,
            error_message=str(exc)[:255],
        )
        raise

    duration_ms = int((time.monotonic() - started) * 1000)
    interaction = VoiceInteraction.objects.create(
        user=user,
        direction=VoiceInteraction.Direction.TTS,
        language=result.language,
        provider=result.provider,
        audio_content_type=result.content_type,
        audio_size_bytes=len(result.audio_bytes),
        sanitized_text=pii_result.sanitized_text,
        duration_ms=duration_ms,
        status=VoiceInteraction.Status.SUCCESS,
    )

    return SynthesizeOutcome(
        interaction=interaction,
        synthesis=result,
        duration_ms=duration_ms,
    )