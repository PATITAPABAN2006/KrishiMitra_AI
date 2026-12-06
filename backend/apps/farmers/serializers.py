from rest_framework import serializers

from .models import FarmerProfile
from .services import calculate_profile_completion


class FarmerProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    phone_number = serializers.CharField(source="user.phone_number", read_only=True)
    profile_completion = serializers.SerializerMethodField()

    class Meta:
        model = FarmerProfile
        fields = (
            "id",
            "email",
            "username",
            "phone_number",
            "full_name",
            "preferred_language",
            "state",
            "district",
            "block",
            "village",
            "land_area_acres",
            "land_ownership",
            "occupation",
            "primary_crops",
            "is_income_tax_payer",
            "profile_completion",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "email",
            "username",
            "phone_number",
            "profile_completion",
            "created_at",
            "updated_at",
        )

    def get_profile_completion(self, obj):
        return calculate_profile_completion(obj)

    def validate_land_area_acres(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Land area in acres cannot be negative.")
        return value