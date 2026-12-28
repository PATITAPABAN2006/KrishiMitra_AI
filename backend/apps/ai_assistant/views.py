from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.conversations.models import Conversation
from integrations.llm import LLMProviderError
from integrations.speech import SpeechProviderError

from .serializers import AssistantChatSerializer, AssistantVoiceTurnSerializer
from .services import run_assistant_turn, run_voice_assistant_turn


class AssistantChatView(APIView):
    """POST /api/v1/assistant/chat/ — Unified Text Chatbot (+ optional auto-speak)."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = AssistantChatSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            payload = run_assistant_turn(
                user=request.user,
                message=data["message"],
                language=data.get("language"),
                conversation_id=data.get("conversation_id"),
                speak=data.get("auto_speak", False),
                status_flag=data.get("status_flag", ""),
            )
        except LLMProviderError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        return Response(payload, status=status.HTTP_200_OK)


class AssistantVoiceTurnView(APIView):
    """POST /api/v1/assistant/voice-turn/ — Hands-free STT -> AI Brain -> Auto-TTS."""

    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = AssistantVoiceTurnSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            payload = run_voice_assistant_turn(
                user=request.user,
                audio_file=data["audio"],
                language=data.get("language"),
                conversation_id=data.get("conversation_id"),
                status_flag=data.get("status_flag", ""),
            )
        except (SpeechProviderError, LLMProviderError) as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        return Response(payload, status=status.HTTP_200_OK)


class ConversationListView(APIView):
    """GET /api/v1/assistant/conversations/ — User's recent conversations."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        conversations = Conversation.objects.filter(user=request.user)[:20]
        return Response(
            [
                {
                    "id": str(c.id),
                    "title": c.title,
                    "language": c.language,
                    "updated_at": c.updated_at.isoformat(),
                }
                for c in conversations
            ]
        )


class ConversationDetailView(APIView):
    """GET /api/v1/assistant/conversations/<uuid>/ — Messages inside one user conversation."""

    permission_classes = [IsAuthenticated]

    def get(self, request, conversation_id):
        conversation = get_object_or_404(
            Conversation, id=conversation_id, user=request.user
        )
        messages = conversation.messages.all()
        return Response(
            {
                "id": str(conversation.id),
                "title": conversation.title,
                "language": conversation.language,
                "messages": [
                    {
                        "id": m.id,
                        "role": m.role,
                        "channel": m.channel,
                        "content": m.content,
                        "language": m.language,
                        "pii_detected": m.pii_detected,
                        "metadata": m.metadata,
                        "created_at": m.created_at.isoformat(),
                    }
                    for m in messages
                ],
            }
        )