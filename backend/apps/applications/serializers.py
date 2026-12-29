from rest_framework import serializers

from .models import ApplicationDraft, ApplicationStep, ApplicationTemplate


class ApplicationStepSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApplicationStep
        fields = [
            "step_number",
            "title",
            "title_od",
            "title_hi",
            "instruction",
            "field_schema",
            "documents_to_carry",
        ]


class ApplicationTemplateSerializer(serializers.ModelSerializer):
    scheme_slug = serializers.CharField(source="scheme.slug", read_only=True)
    steps = ApplicationStepSerializer(many=True, read_only=True)

    class Meta:
        model = ApplicationTemplate
        fields = [
            "id",
            "scheme_slug",
            "title",
            "summary",
            "official_portal_url",
            "estimated_minutes",
            "version",
            "last_verified_at",
            "steps",
        ]


class ApplicationDraftSerializer(serializers.ModelSerializer):
    scheme_slug = serializers.CharField(source="scheme.slug", read_only=True)
    template_detail = ApplicationTemplateSerializer(source="template", read_only=True)
    has_active_quick_fill = serializers.SerializerMethodField()

    class Meta:
        model = ApplicationDraft
        fields = [
            "id",
            "scheme_slug",
            "status",
            "current_step",
            "answers",
            "checklist_state",
            "completion_percent",
            "disclaimer_acknowledged",
            "has_active_quick_fill",
            "template_detail",
            "created_at",
            "updated_at",
        ]

    def get_has_active_quick_fill(self, obj) -> bool:
        from django.utils import timezone

        return obj.quick_fill_tokens.filter(
            revoked_at__isnull=True,
            expires_at__gt=timezone.now(),
        ).exists()


class CreateDraftSerializer(serializers.Serializer):
    scheme_slug = serializers.SlugField(max_length=120)


class UpdateDraftSerializer(serializers.Serializer):
    current_step = serializers.IntegerField(min_value=1, required=False)
    answers = serializers.DictField(required=False)
    checklist_state = serializers.DictField(required=False)
    disclaimer_acknowledged = serializers.BooleanField(required=False)
    status = serializers.ChoiceField(
        choices=ApplicationDraft.Status.choices,
        required=False,
    )