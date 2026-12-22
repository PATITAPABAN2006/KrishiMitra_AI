from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from integrations.speech import TranscriptionResult
from .validators import MAX_AUDIO_SIZE_BYTES

from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.common.pii_guard import scan_and_redact_pii
from .models import VoiceInteraction
import os
from unittest.mock import patch

from django.test import SimpleTestCase

from integrations.speech import (
    MockSpeechProvider,
    SmartSpeechRouter,
    SpeechProviderError,
    SynthesisResult,
    get_speech_provider,
)
from integrations.speech.router import detect_script_language


class SpeechProviderTests(SimpleTestCase):
    def test_factory_defaults_to_mock_provider(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SPEECH_PROVIDER", None)
            provider = get_speech_provider()
        self.assertIsInstance(provider, MockSpeechProvider)

    def test_factory_selects_smart_router(self):
        provider = get_speech_provider("router")
        self.assertIsInstance(provider, SmartSpeechRouter)

    def test_factory_rejects_unknown_provider(self):
        with self.assertRaises(SpeechProviderError):
            get_speech_provider("unknown-provider")

    def test_detect_script_language(self):
        self.assertEqual(detect_script_language("ନମସ୍କାର କୃଷିମିତ୍ର", "en"), "or")
        self.assertEqual(detect_script_language("नमस्कार किसान", "en"), "hi")
        self.assertEqual(detect_script_language("Namaskar farmer", "en"), "en")
        self.assertEqual(detect_script_language("12345", "od"), "or")

    def test_router_routes_odia_to_cartesia_and_hindi_english_to_edge_tts(self):
        provider = SmartSpeechRouter()
        cartesia_result = SynthesisResult(b"RIFFWAVE", "audio/wav", "od", "cartesia")
        edge_hi_result = SynthesisResult(b"MP3HI", "audio/mpeg", "hi", "edge-tts")
        edge_en_result = SynthesisResult(b"MP3EN", "audio/mpeg", "en", "edge-tts")

        with (
            patch.object(
                provider, "_synthesize_odia_cartesia", return_value=cartesia_result
            ) as mock_cartesia,
            patch.object(
                provider, "_synthesize_edge_tts", side_effect=[edge_hi_result, edge_en_result]
            ) as mock_edge,
        ):
            r_od = provider.synthesize("ନମସ୍କାର", language="od")
            r_hi = provider.synthesize("नमस्कार", language="hi")
            r_en = provider.synthesize("Namaskar", language="en")

        self.assertEqual(r_od.provider, "cartesia")
        self.assertEqual(r_hi.provider, "edge-tts")
        self.assertEqual(r_en.provider, "edge-tts")
        mock_cartesia.assert_called_once()
        self.assertEqual(mock_edge.call_count, 2)

    def test_router_requires_env_credentials(self):
        with patch.dict(
            os.environ,
            {"GROQ_API_KEY": "", "CARTESIA_API_KEY": "", "CARTESIA_VOICE_ID": ""},
            clear=False,
        ):
            provider = SmartSpeechRouter()
            with self.assertRaises(SpeechProviderError):
                provider.transcribe(b"audio", language="od")
            with self.assertRaises(SpeechProviderError):
                provider.synthesize("ନମସ୍କାର", language="od")

    def test_mock_transcribe_supports_odia_hindi_english(self):
        provider = MockSpeechProvider()
        for lang in ("od", "hi", "en"):
            result = provider.transcribe(b"fake-audio-bytes", language=lang)
            self.assertEqual(result.language, lang)
            self.assertEqual(result.provider, "mock")
            self.assertTrue(len(result.text) > 0)

    def test_mock_transcribe_rejects_empty_audio_and_invalid_language(self):
        provider = MockSpeechProvider()
        with self.assertRaises(SpeechProviderError):
            provider.transcribe(b"", language="en")
        with self.assertRaises(SpeechProviderError):
            provider.transcribe(b"audio", language="fr")

    def test_mock_synthesize_returns_valid_wav_audio(self):
        provider = MockSpeechProvider()
        result = provider.synthesize("Namaskar farmer!", language="en")
        self.assertEqual(result.content_type, "audio/wav")
        self.assertEqual(result.provider, "mock")
        self.assertTrue(result.audio_bytes.startswith(b"RIFF"))
        self.assertIn(b"WAVE", result.audio_bytes[:16])

    def test_mock_synthesize_rejects_blank_text(self):
        provider = MockSpeechProvider()
        with self.assertRaises(SpeechProviderError):
            provider.synthesize("   ", language="hi")

class PIIGuardTests(SimpleTestCase):
    def test_safe_farming_text_is_not_flagged(self):
        text = "Am I eligible for CM-KISAN 4000 and PM-KISAN 6000 or 12500 in 2026?"
        result = scan_and_redact_pii(text, language="en")
        self.assertFalse(result.detected)
        self.assertEqual(result.types, ())
        self.assertEqual(result.sanitized_text, text)
        self.assertIsNone(result.warning_message)

    def test_redacts_aadhaar_and_returns_odia_warning(self):
        result = scan_and_redact_pii("ମୋ ଆଧାର 2345 6789 0123 ଅଟେ", language="od")
        self.assertTrue(result.detected)
        self.assertIn("AADHAAR", result.types)
        self.assertIn("[REDACTED_AADHAAR]", result.sanitized_text)
        self.assertNotIn("2345 6789 0123", result.sanitized_text)
        self.assertIn("ଆଧାର", result.warning_message)

    def test_redacts_ifsc_and_bank_account(self):
        result = scan_and_redact_pii(
            "My IFSC is SBIN0001234 and bank account 12345678901234",
            language="en",
        )
        self.assertTrue(result.detected)
        self.assertIn("IFSC", result.types)
        self.assertIn("BANK_ACCOUNT", result.types)
        self.assertNotIn("SBIN0001234", result.sanitized_text)
        self.assertNotIn("12345678901234", result.sanitized_text)

    def test_redacts_otp_in_hindi(self):
        result = scan_and_redact_pii("मेरा ओटीपी 482910 है", language="hi")
        self.assertTrue(result.detected)
        self.assertIn("OTP", result.types)
        self.assertIn("[REDACTED_OTP]", result.sanitized_text)
        self.assertNotIn("482910", result.sanitized_text)
        self.assertIn("OTP", result.warning_message)


class VoiceInteractionModelTests(TestCase):
    def test_create_voice_interaction_record(self):
        User = get_user_model()
        user = User.objects.create_user(
            email="voicefarmer@example.com",
            password="StrongPassword123!",
            # full_name="Test Farmer",
        )
        record = VoiceInteraction.objects.create(
            user=user,
            direction=VoiceInteraction.Direction.ASR,
            language=VoiceInteraction.Language.ODIA,
            provider="groq-whisper",
            audio_filename="question.webm",
            audio_content_type="audio/webm",
            audio_size_bytes=24576,
            sanitized_text="ମୋ ଟଙ୍କା କାହିଁକି ବନ୍ଦ ହେଲା?",
            duration_ms=820,
        )
        self.assertEqual(record.status, VoiceInteraction.Status.SUCCESS)
        self.assertFalse(record.pii_detected)
        self.assertIn("ASR", str(record))

class VoiceAPITests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(
            email="farmer_api@example.com",
            password="StrongPassword123!",
        )
        self.other_user = User.objects.create_user(
            email="other_farmer@example.com",
            password="StrongPassword123!",
        )
        self.transcribe_url = reverse("voice-transcribe")
        self.synthesize_url = reverse("voice-synthesize")
        self.history_url = reverse("voice-history")

    def _make_audio_file(self, name="question.wav", content=b"RIFFmockaudio", content_type="audio/wav"):
        return SimpleUploadedFile(name, content, content_type=content_type)

    def test_endpoints_require_authentication(self):
        self.assertEqual(self.client.post(self.transcribe_url).status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.client.post(self.synthesize_url, {"text": "hi"}).status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.client.get(self.history_url).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_transcribe_success_with_mock_provider(self):
        self.client.force_authenticate(user=self.user)
        with patch.dict(os.environ, {"SPEECH_PROVIDER": "mock"}, clear=False):
            response = self.client.post(
                self.transcribe_url,
                {"audio": self._make_audio_file(), "language": "od"},
                format="multipart",
            )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["language"], "od")
        self.assertEqual(response.data["provider"], "mock")
        self.assertFalse(response.data["pii_warning"]["detected"])
        self.assertEqual(VoiceInteraction.objects.filter(user=self.user, direction="ASR").count(), 1)

    def test_transcribe_rejects_invalid_extension(self):
        self.client.force_authenticate(user=self.user)
        bad_file = SimpleUploadedFile("notes.txt", b"not audio", content_type="text/plain")
        response = self.client.post(
            self.transcribe_url,
            {"audio": bad_file, "language": "en"},
            format="multipart",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_transcribe_rejects_oversized_audio(self):
        self.client.force_authenticate(user=self.user)
        huge_file = SimpleUploadedFile(
            "huge.wav",
            b"a" * (MAX_AUDIO_SIZE_BYTES + 1),
            content_type="audio/wav",
        )
        response = self.client.post(
            self.transcribe_url,
            {"audio": huge_file, "language": "en"},
            format="multipart",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_transcribe_masks_detected_pii_before_saving(self):
        self.client.force_authenticate(user=self.user)
        leaky_result = TranscriptionResult(
            text="My Aadhaar is 2345 6789 0123",
            language="en",
            provider="mock",
        )
        with (
            patch.dict(os.environ, {"SPEECH_PROVIDER": "mock"}, clear=False),
            patch.object(MockSpeechProvider, "transcribe", return_value=leaky_result),
        ):
            response = self.client.post(
                self.transcribe_url,
                {"audio": self._make_audio_file(), "language": "en"},
                format="multipart",
            )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["pii_warning"]["detected"])
        self.assertIn("AADHAAR", response.data["pii_warning"]["types"])
        self.assertNotIn("2345 6789 0123", response.data["transcript"])
        saved = VoiceInteraction.objects.get(id=response.data["interaction_id"])
        self.assertTrue(saved.pii_detected)
        self.assertNotIn("2345 6789 0123", saved.sanitized_text)

    def test_synthesize_returns_wav_audio_and_headers(self):
        self.client.force_authenticate(user=self.user)
        with patch.dict(os.environ, {"SPEECH_PROVIDER": "mock"}, clear=False):
            response = self.client.post(
                self.synthesize_url,
                {"text": "Namaskar farmer!", "language": "en"},
                format="json",
            )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "audio/wav")
        self.assertEqual(response["X-Voice-Provider"], "mock")
        self.assertTrue(response.content.startswith(b"RIFF"))
        self.assertEqual(VoiceInteraction.objects.filter(user=self.user, direction="TTS").count(), 1)

    def test_synthesize_blocks_pii_and_returns_warning(self):
        self.client.force_authenticate(user=self.user)
        with patch.object(MockSpeechProvider, "synthesize") as mock_tts:
            response = self.client.post(
                self.synthesize_url,
                {"text": "My IFSC is SBIN0001234", "language": "en"},
                format="json",
            )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(response.data["pii_warning"]["detected"])
        self.assertIn("IFSC", response.data["pii_warning"]["types"])
        mock_tts.assert_not_called()

    def test_synthesize_rejects_text_over_limit(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            self.synthesize_url,
            {"text": "a" * 1001, "language": "en"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_history_is_scoped_to_authenticated_user(self):
        VoiceInteraction.objects.create(
            user=self.user,
            direction="TTS",
            language="od",
            provider="cartesia",
            sanitized_text="ନମସ୍କାର",
        )
        VoiceInteraction.objects.create(
            user=self.other_user,
            direction="TTS",
            language="en",
            provider="edge-tts",
            sanitized_text="Private other user text",
        )
        self.client.force_authenticate(user=self.user)
        response = self.client.get(self.history_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["sanitized_text"], "ନମସ୍କାର")