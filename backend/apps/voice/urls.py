from django.urls import path

from .views import SynthesizeSpeechView, TranscribeAudioView, VoiceHistoryView

urlpatterns = [
    path("transcribe/", TranscribeAudioView.as_view(), name="voice-transcribe"),
    path("synthesize/", SynthesizeSpeechView.as_view(), name="voice-synthesize"),
    path("history/", VoiceHistoryView.as_view(), name="voice-history"),
]