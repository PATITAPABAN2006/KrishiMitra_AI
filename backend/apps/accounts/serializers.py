from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers
from apps.farmers.models import FarmerProfile
from .models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "email", "username", "phone_number", "role", "created_at")
        read_only_fields = ("id", "role", "created_at")


class RegisterSerializer(serializers.ModelSerializer):
    email = serializers.EmailField()
    username = serializers.CharField(required=False, allow_blank=True, max_length=150)
    password = serializers.CharField(write_only=True, min_length=8)
    preferred_language = serializers.ChoiceField(
        choices=FarmerProfile.LANGUAGE_CHOICES,
        default="od",
        write_only=True,
        required=False,
    )

    class Meta:
        model = User
        fields = ("email", "username", "phone_number", "password", "preferred_language")

    def validate_email(self, value):
        email = value.strip().lower()
        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return email

    def validate_username(self, value):
        username = value.strip()
        if username and User.objects.filter(username=username).exists():
            raise serializers.ValidationError("A user with this username already exists.")
        return username

    def validate_phone_number(self, value):
        if value == "":
            return None
        return value

    def validate_password(self, value):
        validate_password(value)
        return value

    @transaction.atomic
    def create(self, validated_data):
        preferred_language = validated_data.pop("preferred_language", "od")
        password = validated_data.pop("password")
        username = validated_data.get("username") or None

        user = User.objects.create_user(
            email=validated_data["email"],
            username=username,
            phone_number=validated_data.get("phone_number"),
            password=password,
            role="FARMER",
        )
        FarmerProfile.objects.create(
            user=user,
            preferred_language=preferred_language,
        )
        return user