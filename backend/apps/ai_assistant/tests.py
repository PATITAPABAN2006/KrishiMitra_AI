import os
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.conversations.models import Conversation
from apps.farmers.models import FarmerProfile
from integrations.llm import MockLLMProvider


class AssistantAPITests(APITestCase):
    def setUp(self):
        self.env_patcher = patch.dict(
            os.environ,
            {
                "LLM_PROVIDER": "mock",
                "SPEECH_PROVIDER": "mock",
                "EMBEDDING_PROVIDER": "mock",
            },
            clear=False,
        )
        self.env_patcher.start()
        self.addCleanup(self.env_patcher.stop)

        call_command("seed_schemes")
        call_command("seed_eligibility_rules")
        call_command("seed_rag_knowledge")

        User = get_user_model()
        self.user = User.objects.create_user(
            email="aifarmer@example.com",
            password="StrongPassword123!",
        )
        self.other_user = User.objects.create_user(
            email="otheraifarmer@example.com",
            password="StrongPassword123!",
        )
        FarmerProfile.objects.create(
            user=self.user,
            state="Odisha",
            land_area_acres=Decimal("2.00"),
            land_ownership="OWNER",
            is_income_tax_payer=False,
        )
        self.chat_url = reverse("assistant-chat")
        self.voice_url = reverse("assistant-voice-turn")

    def test_requires_authentication(self):
        self.assertEqual(self.client.post(self.chat_url, {"message": "hi"}).status_code, 401)
        self.assertEqual(self.client.post(self.voice_url).status_code, 401)

    def test_chat_persists_conversation_memory_and_citations(self):
        self.client.force_authenticate(user=self.user)
        r1 = self.client.post(
            self.chat_url,
            {"message": "Tell me about Odisha CM-KISAN scheme", "language": "en"},
            format="json",
        )
        self.assertEqual(r1.status_code, status.HTTP_200_OK)
        conv_id = r1.data["conversation_id"]
        self.assertTrue(len(r1.data["sources"]) > 0)
        self.assertIsNone(r1.data["audio_base64"])

        r2 = self.client.post(
            self.chat_url,
            {"message": "What documents do I need?", "language": "en", "conversation_id": conv_id},
            format="json",
        )
        self.assertEqual(r2.status_code, status.HTTP_200_OK)
        self.assertEqual(r2.data["conversation_id"], conv_id)
        self.assertEqual(Conversation.objects.get(id=conv_id).messages.count(), 4)

    def test_chat_triggers_benefit_maximizer_tool(self):
        self.client.force_authenticate(user=self.user)
        res = self.client.post(
            self.chat_url,
            {"message": "Which government schemes am I eligible for?", "language": "en"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(res.data["total_annual_benefit_inr"])
        self.assertEqual(len(res.data["benefit_breakdown"]), 3)

    def test_chat_returns_troubleshooting_fix_it_card(self):
        self.client.force_authenticate(user=self.user)
        res = self.client.post(
            self.chat_url,
            {
                "message": "ମୋ ଟଙ୍କା କାହିଁକି ବନ୍ଦ ହେଲା?",
                "language": "od",
                "status_flag": "NPCI DBT Mapper Inactive",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(res.data["troubleshooting_card"])
        self.assertEqual(res.data["troubleshooting_card"]["flag"], "NPCI_DBT_INACTIVE")

    def test_pii_is_blocked_before_calling_llm(self):
        self.client.force_authenticate(user=self.user)
        with patch.object(MockLLMProvider, "generate_reply") as mock_llm:
            res = self.client.post(
                self.chat_url,
                {"message": "My Aadhaar is 2345 6789 0123", "language": "en"},
                format="json",
            )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.data["pii_warning"]["detected"])
        self.assertIn("AADHAAR", res.data["pii_warning"]["types"])
        mock_llm.assert_not_called()

    def test_voice_turn_runs_stt_brain_and_auto_tts_in_one_call(self):
        self.client.force_authenticate(user=self.user)
        audio = SimpleUploadedFile("ask.wav", b"RIFFmockaudio", content_type="audio/wav")
        res = self.client.post(
            self.voice_url,
            {"audio": audio, "language": "od"},
            format="multipart",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["channel"], "VOICE")
        self.assertTrue(bool(res.data["transcript"]))
        self.assertTrue(bool(res.data["reply_text"]))
        self.assertTrue(bool(res.data["audio_base64"]))
        self.assertEqual(res.data["tts_provider"], "mock")

    def test_auto_speak_flag_returns_audio_on_text_chat(self):
        self.client.force_authenticate(user=self.user)
        res = self.client.post(
            self.chat_url,
            {"message": "Namaskar", "language": "en", "auto_speak": True},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(bool(res.data["audio_base64"]))

    def test_conversation_is_isolated_between_users(self):
        conv = Conversation.objects.create(user=self.user, title="Private", language="en")
        self.client.force_authenticate(user=self.other_user)
        detail_url = reverse("assistant-conversation-detail", args=[conv.id])
        self.assertEqual(self.client.get(detail_url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(
            self.client.post(
                self.chat_url,
                {"message": "hello", "conversation_id": str(conv.id)},
                format="json",
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )