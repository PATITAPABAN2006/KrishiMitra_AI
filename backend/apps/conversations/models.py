import uuid

from django.conf import settings
from django.db import models


class Conversation(models.Model):
    """Shared session memory used by BOTH Voice Assistant and Text Chatbot."""

    class Language(models.TextChoices):
        ODIA = "od", "Odia"
        HINDI = "hi", "Hindi"
        ENGLISH = "en", "English"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="conversations",
    )
    title = models.CharField(max_length=160, blank=True, default="New Conversation")
    language = models.CharField(max_length=5, choices=Language.choices, default=Language.ODIA)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        return f"{self.title} ({self.language}) - {self.user}"


class Message(models.Model):
    """Individual user or assistant turn (voice or text) with safe structured metadata."""

    class Role(models.TextChoices):
        USER = "USER", "User"
        ASSISTANT = "ASSISTANT", "Assistant"

    class Channel(models.TextChoices):
        TEXT = "TEXT", "Text Chat"
        VOICE = "VOICE", "Voice Turn"

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    role = models.CharField(max_length=12, choices=Role.choices)
    channel = models.CharField(max_length=10, choices=Channel.choices, default=Channel.TEXT)
    content = models.TextField()
    language = models.CharField(max_length=5, default="en")
    pii_detected = models.BooleanField(default=False)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self) -> str:
        return f"[{self.role}/{self.channel}] {self.content[:50]}"