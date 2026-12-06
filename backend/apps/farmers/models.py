from django.conf import settings
from django.db import models


class FarmerProfile(models.Model):
    LANGUAGE_CHOICES = (
        ("od", "Odia"),
        ("hi", "Hindi"),
        ("en", "English"),
    )

    OWNERSHIP_CHOICES = (
        ("OWNER", "Owner"),
        ("TENANT", "Tenant"),
        ("SHARECROPPER", "Sharecropper"),
        ("LANDLESS", "Landless"),
    )

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="farmer_profile",
    )
    full_name = models.CharField(max_length=150, blank=True, default="")
    preferred_language = models.CharField(
        max_length=5,
        choices=LANGUAGE_CHOICES,
        default="od",
    )
    state = models.CharField(max_length=100, blank=True, default="")
    district = models.CharField(max_length=100, blank=True, default="")
    block = models.CharField(max_length=100, blank=True, default="")
    village = models.CharField(max_length=150, blank=True, default="")
    land_area_acres = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
    )
    land_ownership = models.CharField(
        max_length=20,
        choices=OWNERSHIP_CHOICES,
        blank=True,
        default="",
    )
    occupation = models.CharField(max_length=100, blank=True, default="")
    primary_crops = models.JSONField(default=list, blank=True)
    is_income_tax_payer = models.BooleanField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.full_name or self.user.username} ({self.preferred_language})"