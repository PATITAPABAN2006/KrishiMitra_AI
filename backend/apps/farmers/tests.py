from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from .models import FarmerProfile

User = get_user_model()


class FarmerProfileTests(APITestCase):
    def setUp(self):
        self.url = reverse("farmer-profile")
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
        FarmerProfile.objects.create(user=self.farmer_a, district="Balasore")
        FarmerProfile.objects.create(user=self.farmer_b, district="Cuttack")

        self.admin = User.objects.create_user(
            email="admin@example.com",
            password="StrongPassword@123",
            role="ADMIN",
        )

    def test_unauthenticated_user_cannot_access_profile(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_farmer_can_read_and_update_own_profile(self):
        self.client.force_authenticate(user=self.farmer_a)

        get_res = self.client.get(self.url)
        self.assertEqual(get_res.status_code, status.HTTP_200_OK)
        self.assertEqual(get_res.data["district"], "Balasore")

        patch_res = self.client.patch(
            self.url,
            {"land_area_acres": "2.50"},
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["land_area_acres"], "2.50")

    def test_negative_land_area_is_rejected(self):
        self.client.force_authenticate(user=self.farmer_a)
        response = self.client.patch(
            self.url,
            {"land_area_acres": "-5.00"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("land_area_acres", response.data)

    def test_admin_role_cannot_access_farmer_profile(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_farmer_a_cannot_access_or_modify_farmer_b_profile(self):
        self.client.force_authenticate(user=self.farmer_a)

        self.client.patch(self.url, {"district": "Puri"}, format="json")

        self.farmer_b.farmer_profile.refresh_from_db()
        self.assertEqual(self.farmer_b.farmer_profile.district, "Cuttack")