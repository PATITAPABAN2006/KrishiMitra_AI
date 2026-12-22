from django.conf import settings
from django.db import models


class VoiceInteraction(models.Model):
    """
    Privacy-safe audit log for ASR (Speech-to-Text) and TTS (Text-to-Speech) calls.
    Raw audio bytes are NEVER stored permanently on disk or in the database.
    """

    class Direction(models.TextChoices):
        ASR = "ASR", "Speech to Text (ASR)"
        TTS = "TTS", "Text to Speech (TTS)"

    class Language(models.TextChoices):
        ODIA = "od", "Odia"
        HINDI = "hi", "Hindi"
        ENGLISH = "en", "English"

    class Status(models.TextChoices):
        SUCCESS = "SUCCESS", "Success"
        FAILED = "FAILED", "Failed"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="voice_interactions",
    )
    direction = models.CharField(max_length=10, choices=Direction.choices)
    language = models.CharField(max_length=5, choices=Language.choices, default=Language.ENGLISH)
    provider = models.CharField(max_length=40, help_text="e.g., mock, groq-whisper, cartesia, edge-tts")

    # Non-sensitive metadata only (no permanent audio file storage).
    audio_filename = models.CharField(max_length=255, blank=True, default="")
    audio_content_type = models.CharField(max_length=100, blank=True, default="")
    audio_size_bytes = models.PositiveIntegerField(null=True, blank=True)

    # Always store PII-sanitized text only.
    sanitized_text = models.TextField(blank=True, default="")
    pii_detected = models.BooleanField(default=False)
    pii_types = models.JSONField(default=list, blank=True)

    duration_ms = models.PositiveIntegerField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.SUCCESS)
    error_message = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["direction", "provider"]),
        ]

    def __str__(self) -> str:
        return f"{self.user} | {self.direction} | {self.language} | {self.provider} ({self.status})"