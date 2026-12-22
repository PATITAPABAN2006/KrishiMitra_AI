from django.contrib import admin

from .models import VoiceInteraction


@admin.register(VoiceInteraction)
class VoiceInteractionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "direction",
        "language",
        "provider",
        "status",
        "pii_detected",
        "audio_size_bytes",
        "duration_ms",
        "created_at",
    )
    list_filter = ("direction", "language", "provider", "status", "pii_detected")
    search_fields = ("user__email", "sanitized_text", "provider")
    readonly_fields = (
        "user",
        "direction",
        "language",
        "provider",
        "audio_filename",
        "audio_content_type",
        "audio_size_bytes",
        "sanitized_text",
        "pii_detected",
        "pii_types",
        "duration_ms",
        "status",
        "error_message",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False