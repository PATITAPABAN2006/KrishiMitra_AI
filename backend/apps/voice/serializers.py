from rest_framework import serializers

from integrations.speech import SUPPORTED_LANGUAGES

from .models import VoiceInteraction
from .validators import validate_audio_upload


class TranscribeRequestSerializer(serializers.Serializer):
    audio = serializers.FileField()
    language = serializers.ChoiceField(
        choices=[(lang, lang) for lang in SUPPORTED_LANGUAGES],
        required=False,
    )

    def validate_audio(self, value):
        validate_audio_upload(value)
        return value


class SynthesizeRequestSerializer(serializers.Serializer):
    text = serializers.CharField(max_length=1000, trim_whitespace=True)
    language = serializers.ChoiceField(
        choices=[(lang, lang) for lang in SUPPORTED_LANGUAGES],
        required=False,
    )


class VoiceInteractionSerializer(serializers.ModelSerializer):
    class Meta:
        model = VoiceInteraction
        fields = (
            "id",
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
        read_only_fields = fields