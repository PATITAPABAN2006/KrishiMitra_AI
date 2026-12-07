from decimal import Decimal, InvalidOperation

from rest_framework import serializers

from apps.schemes.models import Scheme
from .models import EligibilityAssessment


class EligibilityCheckSerializer(serializers.Serializer):
    scheme_slug = serializers.SlugField()
    answers = serializers.DictField(required=False, default=dict)

    def validate_scheme_slug(self, value):
        if not Scheme.objects.filter(
            slug=value,
            publication_status=Scheme.PublicationStatus.PUBLISHED,
        ).exists():
            raise serializers.ValidationError(
                "Published scheme not found for this slug."
            )
        return value

    def validate_answers(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("Answers must be a JSON object.")

        if "land_area_acres" in value and value["land_area_acres"] not in (None, ""):
            try:
                acres = Decimal(str(value["land_area_acres"]))
            except (InvalidOperation, TypeError, ValueError):
                raise serializers.ValidationError(
                    {"land_area_acres": "Enter a valid number for land area in acres."}
                )
            if acres < 0:
                raise serializers.ValidationError(
                    {"land_area_acres": "Land area in acres cannot be negative."}
                )

        return value


class EligibilityAssessmentSerializer(serializers.ModelSerializer):
    scheme_slug = serializers.CharField(source="scheme.slug", read_only=True)
    scheme_name = serializers.CharField(source="scheme.name", read_only=True)
    scheme_short_name = serializers.CharField(source="scheme.short_name", read_only=True)
    official_source_url = serializers.URLField(
        source="scheme.official_source_url", read_only=True
    )
    disclaimer = serializers.SerializerMethodField()

    class Meta:
        model = EligibilityAssessment
        fields = (
            "id",
            "scheme_slug",
            "scheme_name",
            "scheme_short_name",
            "official_source_url",
            "outcome",
            "scheme_version",
            "rule_version_used",
            "input_snapshot",
            "matched_criteria",
            "unmet_criteria",
            "missing_information",
            "verification_required",
            "explanation_summary",
            "disclaimer",
            "created_at",
        )

    def get_disclaimer(self, obj):
        return (
            "Preliminary guidance only based on verified scheme rules and your inputs. "
            "This assessment is not an official government approval."
        )