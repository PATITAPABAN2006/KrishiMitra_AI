from rest_framework import serializers

from apps.voice.validators import validate_audio_upload
from integrations.speech import SUPPORTED_LANGUAGES


class AssistantChatSerializer(serializers.Serializer):
    message = serializers.CharField(max_length=1500, trim_whitespace=True)
    language = serializers.ChoiceField(
        choices=[(lang, lang) for lang in SUPPORTED_LANGUAGES],
        required=False,
    )
    conversation_id = serializers.UUIDField(required=False, allow_null=True)
    auto_speak = serializers.BooleanField(required=False, default=False)
    status_flag = serializers.CharField(max_length=50, required=False, allow_blank=True)


class AssistantVoiceTurnSerializer(serializers.Serializer):
    audio = serializers.FileField()
    language = serializers.ChoiceField(
        choices=[(lang, lang) for lang in SUPPORTED_LANGUAGES],
        required=False,
    )
    conversation_id = serializers.UUIDField(required=False, allow_null=True)
    status_flag = serializers.CharField(max_length=50, required=False, allow_blank=True)

    def validate_audio(self, value):
        validate_audio_upload(value)
        return value