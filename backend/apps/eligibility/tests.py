from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.farmers.models import FarmerProfile
from apps.schemes.models import Scheme
from .models import EligibilityAssessment

User = get_user_model()


class EligibilityEngineTests(APITestCase):
    def setUp(self):
        call_command("seed_schemes")
        call_command("seed_eligibility_rules")

        self.check_url = reverse("eligibility-check")
        self.history_url = reverse("eligibility-history")

        self.farmer_a = User.objects.create_user(
            email="farmera@example.com",
            password="StrongPassword@123",
            role="FARMER",
        )
        self.farmer_b = User.objects.create_user(
            email="farmerb@example.com",
            password="StrongPassword@123",
            role="FARMER",
        )
        self.admin = User.objects.create_user(
            email="admin@example.com",
            password="StrongPassword@123",
            role="ADMIN",
        )

        FarmerProfile.objects.create(
            user=self.farmer_a,
            full_name="Kishan Paul",
            state="Odisha",
            district="Bhadrak",
            block="Basudevpur",
            land_ownership="OWNER",
            land_area_acres="2.00",
            primary_crops=["Paddy"],
            is_income_tax_payer=False,
        )
        FarmerProfile.objects.create(user=self.farmer_b)

    def test_unauthenticated_and_admin_cannot_access_eligibility_endpoints(self):
        questions_url = reverse(
            "eligibility-questions", kwargs={"slug": "pm-kisan"}
        )

        self.assertEqual(
            self.client.get(questions_url).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.post(self.check_url, {}, format="json").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.get(self.history_url).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        self.client.force_authenticate(user=self.admin)
        self.assertEqual(
            self.client.get(questions_url).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(
                self.check_url, {"scheme_slug": "pm-kisan"}, format="json"
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_questions_endpoint_deduplicates_and_prefills_from_profile(self):
        self.client.force_authenticate(user=self.farmer_a)
        url = reverse("eligibility-questions", kwargs={"slug": "odisha-cm-kisan"})
        res = self.client.get(url)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        fields = [q["field_name"] for q in res.data["questions"]]
        self.assertEqual(len(fields), len(set(fields)))
        self.assertEqual(fields.count("land_area_acres"), 1)

        by_field = {q["field_name"]: q for q in res.data["questions"]}
        self.assertTrue(by_field["state"]["from_profile"])
        self.assertEqual(by_field["state"]["current_value"], "Odisha")
        self.assertFalse(by_field["has_agristack_and_ekyc"]["from_profile"])
        self.assertIsNone(by_field["has_agristack_and_ekyc"]["current_value"])

    def test_pm_kisan_outcomes_and_income_tax_disqualification(self):
        self.client.force_authenticate(user=self.farmer_a)

        # 1. Missing mandatory info
        res_missing = self.client.post(
            self.check_url,
            {"scheme_slug": "pm-kisan", "answers": {}},
            format="json",
        )
        self.assertEqual(res_missing.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            res_missing.data["outcome"],
            EligibilityAssessment.Outcome.INSUFFICIENT_INFORMATION,
        )

        # 2. Disqualifying condition (tax payer=True) overrides missing info
        res_ineligible = self.client.post(
            self.check_url,
            {
                "scheme_slug": "pm-kisan",
                "answers": {"is_income_tax_payer": True},
            },
            format="json",
        )
        self.assertEqual(
            res_ineligible.data["outcome"],
            EligibilityAssessment.Outcome.PRELIMINARY_INELIGIBLE,
        )

        # 3. Mandatory satisfied, official verification still unconfirmed
        res_verify = self.client.post(
            self.check_url,
            {
                "scheme_slug": "pm-kisan",
                "answers": {
                    "is_indian_citizen": True,
                    "has_excluded_category": False,
                },
            },
            format="json",
        )
        self.assertEqual(
            res_verify.data["outcome"],
            EligibilityAssessment.Outcome.OFFICIAL_VERIFICATION_REQUIRED,
        )

        # 4. All passed
        res_eligible = self.client.post(
            self.check_url,
            {
                "scheme_slug": "pm-kisan",
                "answers": {
                    "is_indian_citizen": True,
                    "has_excluded_category": False,
                    "has_aadhaar_ekyc_and_land_records": True,
                },
            },
            format="json",
        )
        self.assertEqual(
            res_eligible.data["outcome"],
            EligibilityAssessment.Outcome.PRELIMINARY_ELIGIBLE,
        )
        self.assertIn("disclaimer", res_eligible.data)

    def test_odisha_cm_kisan_boundary_and_landless_track(self):
        self.client.force_authenticate(user=self.farmer_a)

        # Just under 4.94 acres -> Eligible
        res_under = self.client.post(
            self.check_url,
            {
                "scheme_slug": "odisha-cm-kisan",
                "answers": {
                    "land_area_acres": "4.93",
                    "has_agristack_and_ekyc": True,
                },
            },
            format="json",
        )
        self.assertEqual(
            res_under.data["outcome"],
            EligibilityAssessment.Outcome.PRELIMINARY_ELIGIBLE,
        )

        # Exact boundary 4.94 acres (< 4.94 fails) -> Ineligible
        res_over = self.client.post(
            self.check_url,
            {
                "scheme_slug": "odisha-cm-kisan",
                "answers": {
                    "land_area_acres": "4.94",
                    "has_agristack_and_ekyc": True,
                },
            },
            format="json",
        )
        self.assertEqual(
            res_over.data["outcome"],
            EligibilityAssessment.Outcome.PRELIMINARY_INELIGIBLE,
        )

        # Landless agricultural household track (0 acres) -> Eligible
        res_landless = self.client.post(
            self.check_url,
            {
                "scheme_slug": "odisha-cm-kisan",
                "answers": {
                    "land_ownership": "LANDLESS",
                    "land_area_acres": "0.00",
                    "depends_on_manual_agri_labor": True,
                    "has_agristack_and_ekyc": True,
                },
            },
            format="json",
        )
        self.assertEqual(
            res_landless.data["outcome"],
            EligibilityAssessment.Outcome.PRELIMINARY_ELIGIBLE,
        )

        # Non-Odisha resident -> Ineligible
        res_other_state = self.client.post(
            self.check_url,
            {
                "scheme_slug": "odisha-cm-kisan",
                "answers": {
                    "state": "Bihar",
                    "has_agristack_and_ekyc": True,
                },
            },
            format="json",
        )
        self.assertEqual(
            res_other_state.data["outcome"],
            EligibilityAssessment.Outcome.PRELIMINARY_INELIGIBLE,
        )

    def test_pmfby_sharecropper_and_verification_outcome(self):
        self.client.force_authenticate(user=self.farmer_a)

        res_verify = self.client.post(
            self.check_url,
            {
                "scheme_slug": "pmfby",
                "answers": {"land_ownership": "SHARECROPPER"},
            },
            format="json",
        )
        self.assertEqual(
            res_verify.data["outcome"],
            EligibilityAssessment.Outcome.OFFICIAL_VERIFICATION_REQUIRED,
        )

        res_eligible = self.client.post(
            self.check_url,
            {
                "scheme_slug": "pmfby",
                "answers": {
                    "land_ownership": "SHARECROPPER",
                    "is_notified_crop_and_area": True,
                },
            },
            format="json",
        )
        self.assertEqual(
            res_eligible.data["outcome"],
            EligibilityAssessment.Outcome.PRELIMINARY_ELIGIBLE,
        )

        res_landless = self.client.post(
            self.check_url,
            {
                "scheme_slug": "pmfby",
                "answers": {"land_ownership": "LANDLESS", "land_area_acres": "0.00"},
            },
            format="json",
        )
        self.assertEqual(
            res_landless.data["outcome"],
            EligibilityAssessment.Outcome.PRELIMINARY_INELIGIBLE,
        )

    def test_invalid_inputs_and_draft_scheme_rejected(self):
        self.client.force_authenticate(user=self.farmer_a)

        res_neg = self.client.post(
            self.check_url,
            {"scheme_slug": "pm-kisan", "answers": {"land_area_acres": "-2.0"}},
            format="json",
        )
        self.assertEqual(res_neg.status_code, status.HTTP_400_BAD_REQUEST)

        res_nan = self.client.post(
            self.check_url,
            {"scheme_slug": "pm-kisan", "answers": {"land_area_acres": "abc"}},
            format="json",
        )
        self.assertEqual(res_nan.status_code, status.HTTP_400_BAD_REQUEST)

        Scheme.objects.create(
            name="Draft Hidden Scheme",
            slug="draft-hidden",
            description="Not yet published.",
            publication_status=Scheme.PublicationStatus.DRAFT,
        )
        res_draft = self.client.post(
            self.check_url,
            {"scheme_slug": "draft-hidden", "answers": {}},
            format="json",
        )
        self.assertEqual(res_draft.status_code, status.HTTP_400_BAD_REQUEST)

    def test_assessment_history_is_isolated_per_farmer(self):
        self.client.force_authenticate(user=self.farmer_a)
        self.client.post(
            self.check_url,
            {"scheme_slug": "pm-kisan", "answers": {}},
            format="json",
        )

        res_a = self.client.get(self.history_url)
        self.assertEqual(res_a.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_a.data), 1)

        self.client.force_authenticate(user=self.farmer_b)
        res_b = self.client.get(self.history_url)
        self.assertEqual(res_b.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_b.data), 0)

    def test_scheme_without_rules_requires_official_verification(self):
        Scheme.objects.create(
            name="New Unruled Scheme",
            slug="new-unruled",
            description="Published scheme awaiting rule setup.",
            official_source_url="https://example.gov.in",
            last_verified_at=date(2026, 12, 6),
            publication_status=Scheme.PublicationStatus.PUBLISHED,
        )
        self.client.force_authenticate(user=self.farmer_a)
        res = self.client.post(
            self.check_url,
            {"scheme_slug": "new-unruled", "answers": {}},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            res.data["outcome"],
            EligibilityAssessment.Outcome.OFFICIAL_VERIFICATION_REQUIRED,
        )

class BenefitMaximizerTests(APITestCase):
    def setUp(self):
        call_command("seed_schemes")
        call_command("seed_eligibility_rules")
        User = get_user_model()
        self.user = User.objects.create_user(
            email="maximizer@example.com",
            password="StrongPassword123!",
            role="FARMER",
        )
        self.url = reverse("eligibility-maximize")

    def test_requires_authentication(self):
        response = self.client.post(self.url, {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_small_marginal_farmer_gets_combined_10000_excluding_pmfby_cash(self):
        FarmerProfile.objects.create(
            user=self.user,
            state="Odisha",
            land_area_acres=Decimal("2.50"),
            land_ownership="OWNER",
            primary_crops="Paddy",
            is_income_tax_payer=False,
        )
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            self.url,
            {
                "answers": {
                    "is_indian_citizen": True,
                    "has_excluded_category": False,
                    "has_aadhaar_ekyc_and_land_records": True,
                    "has_agristack_and_ekyc": True,
                    "is_notified_crop_and_area": True,
                }
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["total_annual_benefit_inr"], 10000)
        self.assertEqual(response.data["eligible_cash_scheme_count"], 2)
        self.assertEqual(len(response.data["additional_eligible_supports"]), 1)
        self.assertEqual(response.data["additional_eligible_supports"][0]["scheme_slug"], "pmfby")

    def test_landless_household_cm_kisan_track_returns_12500(self):
        FarmerProfile.objects.create(
            user=self.user,
            state="Odisha",
            land_area_acres=Decimal("0.00"),
            land_ownership="LANDLESS",
            is_income_tax_payer=False,
        )
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            self.url,
            {
                "answers": {
                    "is_indian_citizen": True,
                    "has_excluded_category": False,
                    "has_aadhaar_ekyc_and_land_records": False,
                    "depends_on_manual_agri_labor": True,
                    "has_agristack_and_ekyc": True,
                    "is_notified_crop_and_area": False,
                }
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Landless farmer qualifies for CM-KISAN Landless track (₹12,500) and NOT PM-KISAN / PMFBY.
        self.assertEqual(response.data["total_annual_benefit_inr"], 12500)
        self.assertEqual(response.data["eligible_cash_scheme_count"], 1)
    def test_rejects_non_dict_answers(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(self.url, {"answers": ["invalid"]}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_empty_answers_reports_potential_additional_benefit(self):
        FarmerProfile.objects.create(
            user=self.user,
            state="Odisha",
            land_area_acres=Decimal("1.50"),
            land_ownership="OWNER",
            is_income_tax_payer=False,
        )
        self.client.force_authenticate(user=self.user)
        response = self.client.post(self.url, {"answers": {}}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreater(response.data["potential_additional_inr"], 0)
        self.assertTrue(len(response.data["missing_questions"]) > 0)