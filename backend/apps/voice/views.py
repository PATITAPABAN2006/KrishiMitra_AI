from django.http import HttpResponse
from rest_framework import generics, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from integrations.speech import SpeechProviderError

from .models import VoiceInteraction
from .serializers import (
    SynthesizeRequestSerializer,
    TranscribeRequestSerializer,
    VoiceInteractionSerializer,
)
from .services import VoicePIIBlockedError, synthesize_speech, transcribe_audio


class TranscribeAudioView(APIView):
    """POST /api/v1/voice/transcribe/ — Audio upload -> PII-sanitized text."""

    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = TranscribeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            outcome = transcribe_audio(
                user=request.user,
                audio_file=serializer.validated_data["audio"],
                language=serializer.validated_data.get("language"),
            )
        except SpeechProviderError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response(
            {
                "interaction_id": outcome.interaction.id,
                "transcript": outcome.transcript,
                "language": outcome.language,
                "provider": outcome.provider,
                "duration_ms": outcome.duration_ms,
                "pii_warning": {
                    "detected": outcome.pii_result.detected,
                    "types": list(outcome.pii_result.types),
                    "message": outcome.pii_result.warning_message,
                },
            },
            status=status.HTTP_200_OK,
        )


class SynthesizeSpeechView(APIView):
    """POST /api/v1/voice/synthesize/ — Text -> playable binary audio (WAV/MP3)."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = SynthesizeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            outcome = synthesize_speech(
                user=request.user,
                text=serializer.validated_data["text"],
                language=serializer.validated_data.get("language"),
            )
        except VoicePIIBlockedError as exc:
            return Response(
                {
                    "detail": exc.pii_result.warning_message,
                    "pii_warning": {
                        "detected": True,
                        "types": list(exc.pii_result.types),
                        "message": exc.pii_result.warning_message,
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        except SpeechProviderError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        response = HttpResponse(
            outcome.synthesis.audio_bytes,
            content_type=outcome.synthesis.content_type,
            status=status.HTTP_200_OK,
        )
        response["X-Voice-Interaction-Id"] = str(outcome.interaction.id)
        response["X-Voice-Provider"] = outcome.synthesis.provider
        response["X-Voice-Language"] = outcome.synthesis.language
        response["X-Voice-Duration-Ms"] = str(outcome.duration_ms)
        return response


class VoiceHistoryView(generics.ListAPIView):
    """GET /api/v1/voice/history/ — Current user's latest 20 voice interactions."""

    permission_classes = [IsAuthenticated]
    serializer_class = VoiceInteractionSerializer

    def get_queryset(self):
        return VoiceInteraction.objects.filter(user=self.request.user)[:20]