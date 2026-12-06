from datetime import date

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Scheme, SchemeDocument


class SchemeKnowledgeBaseTests(APITestCase):
    def setUp(self):
        self.verified_date = date(2026, 12, 6)

        self.pm_kisan = Scheme.objects.create(
            name="PM-KISAN Test",
            slug="pm-kisan-test",
            short_name="PM-KISAN",
            scheme_level=Scheme.SchemeLevel.CENTRAL,
            state="",
            department="Ministry of Agriculture",
            description="Direct annual income support for farmer families.",
            benefits="Rs. 6,000 per year in three installments.",
            official_source_url="https://pmkisan.gov.in",
            last_verified_at=self.verified_date,
            publication_status=Scheme.PublicationStatus.PUBLISHED,
        )
        self.cm_kisan = Scheme.objects.create(
            name="Odisha CM-KISAN Test",
            slug="odisha-cm-kisan-test",
            short_name="CM-KISAN",
            scheme_level=Scheme.SchemeLevel.STATE,
            state="Odisha",
            department="Odisha Agriculture Department",
            description="State livelihood and income support for Odisha farmers.",
            benefits="Rs. 4,000 per year for small and marginal farmers.",
            official_source_url="https://cmkisan.odisha.gov.in",
            last_verified_at=self.verified_date,
            publication_status=Scheme.PublicationStatus.PUBLISHED,
        )
        self.draft_scheme = Scheme.objects.create(
            name="Unverified Draft Scheme",
            slug="unverified-draft",
            scheme_level=Scheme.SchemeLevel.CENTRAL,
            description="Crop insurance draft awaiting verification.",
            publication_status=Scheme.PublicationStatus.DRAFT,
        )

        self.active_doc = SchemeDocument.objects.create(
            scheme=self.pm_kisan,
            title="Active Guideline",
            language=SchemeDocument.Language.ENGLISH,
            source_url="https://pmkisan.gov.in",
            is_active=True,
        )
        self.inactive_doc = SchemeDocument.objects.create(
            scheme=self.pm_kisan,
            title="Outdated Archived Guideline",
            language=SchemeDocument.Language.ENGLISH,
            source_url="https://pmkisan.gov.in",
            is_active=False,
        )

    def test_published_scheme_requires_source_url_and_verified_date(self):
        invalid_scheme = Scheme(
            name="Incomplete Published Scheme",
            slug="incomplete-published",
            description="Missing source and verification date.",
            publication_status=Scheme.PublicationStatus.PUBLISHED,
        )
        with self.assertRaises(ValidationError) as ctx:
            invalid_scheme.full_clean()

        self.assertIn("official_source_url", ctx.exception.message_dict)
        self.assertIn("last_verified_at", ctx.exception.message_dict)

    def test_list_returns_only_published_schemes(self):
        response = self.client.get(reverse("scheme-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        slugs = [item["slug"] for item in response.data]
        self.assertIn("pm-kisan-test", slugs)
        self.assertIn("odisha-cm-kisan-test", slugs)
        self.assertNotIn("unverified-draft", slugs)

    def test_list_filters_by_level_state_and_search(self):
        state_response = self.client.get(
            reverse("scheme-list"), {"level": "STATE", "state": "Odisha"}
        )
        self.assertEqual(state_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(state_response.data), 1)
        self.assertEqual(state_response.data[0]["slug"], "odisha-cm-kisan-test")

        search_response = self.client.get(
            reverse("scheme-list"), {"search": "livelihood"}
        )
        self.assertEqual(search_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(search_response.data), 1)
        self.assertEqual(search_response.data[0]["slug"], "odisha-cm-kisan-test")

    def test_detail_hides_inactive_documents_and_blocks_drafts(self):
        detail_url = reverse("scheme-detail", kwargs={"slug": "pm-kisan-test"})
        response = self.client.get(detail_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        doc_titles = [doc["title"] for doc in response.data["documents"]]
        self.assertEqual(doc_titles, ["Active Guideline"])

        draft_url = reverse("scheme-detail", kwargs={"slug": "unverified-draft"})
        draft_response = self.client.get(draft_url)
        self.assertEqual(draft_response.status_code, status.HTTP_404_NOT_FOUND)

    def test_seed_schemes_command_is_idempotent(self):
        call_command("seed_schemes")
        call_command("seed_schemes")

        seeded_slugs = list(
            Scheme.objects.filter(
                slug__in=["pm-kisan", "odisha-cm-kisan", "pmfby"]
            ).values_list("slug", flat=True)
        )
        self.assertEqual(len(seeded_slugs), 3)