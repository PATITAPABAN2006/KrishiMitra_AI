from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
import os
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.farmers.models import FarmerProfile

from .models import ApplicationDraft, ApplicationStep, ApplicationTemplate, QuickFillToken

User = get_user_model()


class ApplicationsBackendTests(TestCase):
    def setUp(self):
        call_command("seed_schemes")
        call_command("seed_application_templates")

        self.farmer = User.objects.create_user(
            email="farmer@example.com",
            password="StrongPassword123!",
        )
        FarmerProfile.objects.update_or_create(
            user=self.farmer,
            defaults={
                "full_name": "Ramesh Sahoo",
                "preferred_language": "od",
                "state": "Odisha",
                "district": "Jajpur",
                "block": "Jajpur Sadar",
                "village": "Kantia",
                "land_area_acres": "2.50",
                "land_ownership": "OWNER",
                "primary_crops": ["Paddy"],
                "is_income_tax_payer": False,
            },
        )
        self.other_user = User.objects.create_user(
            email="other@example.com",
            password="StrongPassword123!",
        )

        self.client = APIClient()
        self.client.force_authenticate(user=self.farmer)

    def test_seed_application_templates_is_idempotent(self):
        self.assertEqual(ApplicationTemplate.objects.count(), 3)
        self.assertEqual(ApplicationStep.objects.count(), 9)
        call_command("seed_application_templates")
        self.assertEqual(ApplicationTemplate.objects.count(), 3)
        self.assertEqual(ApplicationStep.objects.count(), 9)

    def test_create_draft_prefills_safe_profile_fields(self):
        resp = self.client.post("/api/v1/applications/drafts/", {"scheme_slug": "pm-kisan"}, format="json")
        self.assertEqual(resp.status_code, 201)
        answers = resp.data["answers"]
        self.assertEqual(answers["full_name"], "Ramesh Sahoo")
        self.assertEqual(answers["district"], "Jajpur")
        self.assertEqual(answers["is_income_tax_payer"], "No")
        self.assertGreater(resp.data["completion_percent"], 0)

    def test_update_draft_blocks_pii_values_and_forbidden_keys(self):
        create_resp = self.client.post("/api/v1/applications/drafts/", {"scheme_slug": "pm-kisan"}, format="json")
        draft_id = create_resp.data["id"]

        bad_key = self.client.patch(
            f"/api/v1/applications/drafts/{draft_id}/",
            {"answers": {"aadhaar_number": "123456789012"}},
            format="json",
        )
        self.assertEqual(bad_key.status_code, 400)

        bad_value = self.client.patch(
            f"/api/v1/applications/drafts/{draft_id}/",
            {"answers": {"khata_number_note": "IFSC SBIN0001234"}},
            format="json",
        )
        self.assertEqual(bad_value.status_code, 400)

    def test_draft_isolation_blocks_other_user(self):
        create_resp = self.client.post("/api/v1/applications/drafts/", {"scheme_slug": "pmfby"}, format="json")
        draft_id = create_resp.data["id"]

        other_client = APIClient()
        other_client.force_authenticate(user=self.other_user)
        resp = other_client.get(f"/api/v1/applications/drafts/{draft_id}/")
        self.assertEqual(resp.status_code, 404)

    def test_quick_fill_hashes_token_and_enforces_expiry_and_revocation(self):
        create_resp = self.client.post("/api/v1/applications/drafts/", {"scheme_slug": "odisha-cm-kisan"}, format="json")
        draft_id = create_resp.data["id"]

        tok_resp = self.client.post(f"/api/v1/applications/drafts/{draft_id}/quick-fill-token/")
        self.assertEqual(tok_resp.status_code, 201)
        raw_token = tok_resp.data["token"]

        token_row = QuickFillToken.objects.get(draft_id=draft_id)
        self.assertNotEqual(token_row.token_hash, raw_token)
        self.assertEqual(len(token_row.token_hash), 64)

        # Public read succeeds with no-store & noindex headers and zero email
        anon = APIClient()
        pub_resp = anon.get(f"/api/v1/applications/quick-fill/{raw_token}/")
        self.assertEqual(pub_resp.status_code, 200)
        self.assertIn("no-store", pub_resp["Cache-Control"])
        self.assertEqual(pub_resp["X-Robots-Tag"], "noindex, nofollow")
        self.assertNotIn("farmer@example.com", str(pub_resp.data))

        # Invalid token returns 404
        bad_resp = anon.get("/api/v1/applications/quick-fill/does-not-exist-123/")
        self.assertEqual(bad_resp.status_code, 404)

        # Revoke token -> 410 Gone
        rev_resp = self.client.delete(f"/api/v1/applications/drafts/{draft_id}/quick-fill-token/")
        self.assertEqual(rev_resp.status_code, 200)
        self.assertEqual(anon.get(f"/api/v1/applications/quick-fill/{raw_token}/").status_code, 410)

        # Fresh token manually expired -> 410 Gone
        tok_resp_2 = self.client.post(f"/api/v1/applications/drafts/{draft_id}/quick-fill-token/")
        raw_token_2 = tok_resp_2.data["token"]
        QuickFillToken.objects.filter(revoked_at__isnull=True).update(
            expires_at=timezone.now() - timedelta(minutes=1)
        )
        self.assertEqual(anon.get(f"/api/v1/applications/quick-fill/{raw_token_2}/").status_code, 410)
        self.assertTrue(ApplicationDraft.objects.filter(id=draft_id).exists())

    def test_pdf_export_returns_valid_pdf_and_creates_hashed_qr_token(self):
        create_resp = self.client.post("/api/v1/applications/drafts/", {"scheme_slug": "pm-kisan"}, format="json")
        draft_id = create_resp.data["id"]

        pdf_resp = self.client.get(f"/api/v1/applications/drafts/{draft_id}/pdf/")
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertEqual(pdf_resp["Content-Type"], "application/pdf")
        self.assertIn("no-store", pdf_resp["Cache-Control"])
        self.assertTrue(pdf_resp.content.startswith(b"%PDF"))

        token_row = QuickFillToken.objects.get(draft_id=draft_id)
        self.assertEqual(len(token_row.token_hash), 64)

        other_client = APIClient()
        other_client.force_authenticate(user=self.other_user)
        self.assertEqual(other_client.get(f"/api/v1/applications/drafts/{draft_id}/pdf/").status_code, 404)

    def test_pdf_escapes_special_characters_safely(self):
        create_resp = self.client.post("/api/v1/applications/drafts/", {"scheme_slug": "pm-kisan"}, format="json")
        draft_id = create_resp.data["id"]
        self.client.patch(
            f"/api/v1/applications/drafts/{draft_id}/",
            {"answers": {"full_name": "Ramesh & Sons <Plot 4>"}},
            format="json",
        )
        pdf_resp = self.client.get(f"/api/v1/applications/drafts/{draft_id}/pdf/")
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertTrue(pdf_resp.content.startswith(b"%PDF"))

    def _fake_png(self, marker: bytes = b"") -> SimpleUploadedFile:
        return SimpleUploadedFile(
            "ror.png",
            b"\x89PNG\r\n\x1a\n" + marker + b"FAKE_IMAGE_BYTES",
            content_type="image/png",
        )

    @patch.dict(os.environ, {"VISION_PROVIDER": "mock"})
    def test_ror_audit_detects_amber_spelling_mismatch_in_ram(self):
        resp = self.client.post(
            "/api/v1/applications/audit-ror/",
            {"document": self._fake_png()},
            format="multipart",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(resp.data["stored"])
        self.assertIn("no-store", resp["Cache-Control"])
        codes = [a["code"] for a in resp.data["audit_alerts"]]
        self.assertIn("NAME_SPELLING_MISMATCH", codes)
        self.assertIn("AREA_MISMATCH", codes)

    @patch.dict(os.environ, {"VISION_PROVIDER": "mock"})
    def test_ror_audit_exact_match_returns_green(self):
        resp = self.client.post(
            "/api/v1/applications/audit-ror/",
            {"document": self._fake_png(b"EXACT_MATCH")},
            format="multipart",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["audit_alerts"][0]["severity"], "GREEN")

    @patch.dict(os.environ, {"VISION_PROVIDER": "mock"})
    def test_ror_audit_rejects_sensitive_id_and_fake_extension(self):
        bad_id = self.client.post(
            "/api/v1/applications/audit-ror/",
            {"document": self._fake_png(b"SENSITIVE_ID")},
            format="multipart",
        )
        self.assertEqual(bad_id.status_code, 400)

        fake_file = SimpleUploadedFile("fake.png", b"NOT_A_REAL_PNG", content_type="image/png")
        bad_sig = self.client.post(
            "/api/v1/applications/audit-ror/",
            {"document": fake_file},
            format="multipart",
        )
        self.assertEqual(bad_sig.status_code, 400)