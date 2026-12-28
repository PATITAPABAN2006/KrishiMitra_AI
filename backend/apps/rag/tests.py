import os
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase

from apps.conversations.models import Conversation, Message

from .models import KnowledgeChunk
from .services import (
    bm25_scores,
    chunk_text,
    decode_troubleshooting_issue,
    hybrid_search_knowledge,
    reciprocal_rank_fusion,
)


class RagAlgorithmTests(SimpleTestCase):
    def test_chunk_text_splits_long_text_with_overlap(self):
        long_text = "Odisha farmer scheme benefit. " * 40
        chunks = chunk_text(long_text, max_chars=200, overlap=30)
        self.assertGreater(len(chunks), 2)
        self.assertTrue(all(len(c) <= 200 for c in chunks))

    def test_bm25_ranks_exact_keyword_match_highest(self):
        docs = [
            "PMFBY provides crop insurance coverage.",
            "NPCI DBT mapper inactive stops direct bank transfer installments.",
            "Apply online with land records.",
        ]
        scores = bm25_scores("NPCI DBT inactive", docs)
        self.assertGreater(scores[1], scores[0])
        self.assertGreater(scores[1], scores[2])

    def test_rrf_combines_both_rankings(self):
        fused = reciprocal_rank_fusion([1, 0, 2], [0, 1, 2], rrf_k=60)
        self.assertEqual(fused[0], fused[1])
        self.assertGreater(fused[0], fused[2])


class RagDatabaseTests(TestCase):
    def setUp(self):
        self.env_patcher = patch.dict(os.environ, {"EMBEDDING_PROVIDER": "mock"}, clear=False)
        self.env_patcher.start()
        self.addCleanup(self.env_patcher.stop)
        call_command("seed_schemes")
        call_command("seed_rag_knowledge")

    def test_seed_rag_knowledge_is_idempotent(self):
        initial_count = KnowledgeChunk.objects.count()
        self.assertGreater(initial_count, 5)
        call_command("seed_rag_knowledge")
        self.assertEqual(KnowledgeChunk.objects.count(), initial_count)

    def test_hybrid_search_finds_cm_kisan_guidance(self):
        hits = hybrid_search_knowledge("Odisha CM-KISAN benefits", top_k=3)
        self.assertTrue(len(hits) > 0)
        self.assertTrue(any(h["scheme_slug"] == "odisha-cm-kisan" for h in hits))
        self.assertTrue(bool(hits[0]["official_source_url"]))

    def test_decode_troubleshooting_by_flag_and_odia_query(self):
        card_flag = decode_troubleshooting_issue("NPCI DBT Mapper Inactive")
        self.assertIsNotNone(card_flag)
        self.assertEqual(card_flag["flag"], "NPCI_DBT_INACTIVE")
        self.assertTrue(bool(card_flag["where_to_visit"]))

        card_odia = decode_troubleshooting_issue("ମୋ ଟଙ୍କା କାହିଁକି ବନ୍ଦ ହେଲା?")
        self.assertIsNotNone(card_odia)
        self.assertEqual(card_odia["flag"], "FTO_NOT_GENERATED")
        self.assertTrue(bool(card_odia["reason_od"]))

    def test_conversation_and_message_storage(self):
        User = get_user_model()
        user = User.objects.create_user(
            email="chatfarmer@example.com",
            password="StrongPassword123!",
        )
        conv = Conversation.objects.create(user=user, title="PM-KISAN Help", language="od")
        msg = Message.objects.create(
            conversation=conv,
            role=Message.Role.USER,
            channel=Message.Channel.VOICE,
            content="ମୋ ଟଙ୍କା କାହିଁକି ବନ୍ଦ ହେଲା?",
            language="od",
        )
        self.assertEqual(conv.messages.count(), 1)
        self.assertEqual(msg.channel, Message.Channel.VOICE)