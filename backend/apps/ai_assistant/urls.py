from django.urls import path

from .views import (
    AssistantChatView,
    AssistantVoiceTurnView,
    ConversationDetailView,
    ConversationListView,
)

urlpatterns = [
    path("chat/", AssistantChatView.as_view(), name="assistant-chat"),
    path("voice-turn/", AssistantVoiceTurnView.as_view(), name="assistant-voice-turn"),
    path("conversations/", ConversationListView.as_view(), name="assistant-conversations"),
    path(
        "conversations/<uuid:conversation_id>/",
        ConversationDetailView.as_view(),
        name="assistant-conversation-detail",
    ),
]