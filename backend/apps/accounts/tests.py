from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class AccountAuthTests(APITestCase):
    def setUp(self):
        self.register_url = reverse("auth-register")
        self.login_url = reverse("auth-login")
        self.refresh_url = reverse("auth-refresh")

    def test_farmer_registration_succeeds_and_creates_profile(self):
        payload = {
            "email": "Ramesh@Example.com",
            "password": "StrongPassword@123",
            "preferred_language": "od",
        }
        response = self.client.post(self.register_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["user"]["email"], "ramesh@example.com")
        self.assertEqual(response.data["user"]["role"], "FARMER")
        self.assertIn("access", response.data["tokens"])
        self.assertIn("refresh", response.data["tokens"])

        user = User.objects.get(email="ramesh@example.com")
        self.assertTrue(hasattr(user, "farmer_profile"))
        self.assertEqual(user.farmer_profile.preferred_language, "od")

    def test_duplicate_email_is_rejected(self):
        User.objects.create_user(email="ramesh@example.com", password="StrongPassword@123")
        payload = {
            "email": "RAMESH@example.com",
            "password": "StrongPassword@123",
        }
        response = self.client.post(self.register_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    def test_weak_password_is_rejected(self):
        payload = {
            "email": "weak@example.com",
            "password": "12345678",
        }
        response = self.client.post(self.register_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", response.data)

    def test_public_registration_cannot_assign_admin_role(self):
        payload = {
            "email": "hacker@example.com",
            "password": "StrongPassword@123",
            "role": "ADMIN",
        }
        response = self.client.post(self.register_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email="hacker@example.com")
        self.assertEqual(user.role, "FARMER")

    def test_login_and_token_refresh_work(self):
        User.objects.create_user(email="login@example.com", password="StrongPassword@123")

        bad_res = self.client.post(
            self.login_url,
            {"email": "login@example.com", "password": "WrongPassword@999"},
            format="json",
        )
        self.assertEqual(bad_res.status_code, status.HTTP_401_UNAUTHORIZED)

        login_res = self.client.post(
            self.login_url,
            {"email": "login@example.com", "password": "StrongPassword@123"},
            format="json",
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        self.assertIn("access", login_res.data)
        self.assertIn("refresh", login_res.data)

        refresh_res = self.client.post(
            self.refresh_url,
            {"refresh": login_res.data["refresh"]},
            format="json",
        )
        self.assertEqual(refresh_res.status_code, status.HTTP_200_OK)
        self.assertIn("access", refresh_res.data)