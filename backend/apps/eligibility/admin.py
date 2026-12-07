from django.contrib import admin

from .models import EligibilityAssessment, SchemeEligibilityRule


@admin.register(SchemeEligibilityRule)
class SchemeEligibilityRuleAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "scheme",
        "rule_group",
        "field_name",
        "operator",
        "rule_category",
        "rule_version",
        "display_order",
        "is_active",
    )
    list_filter = ("scheme", "rule_category", "operator", "is_active", "rule_version")
    search_fields = ("title", "rule_code", "field_name", "scheme__name")
    ordering = ("scheme", "display_order", "id")


@admin.register(EligibilityAssessment)
class EligibilityAssessmentAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "scheme",
        "outcome",
        "rule_version_used",
        "created_at",
    )
    list_filter = ("outcome", "scheme", "rule_version_used")
    search_fields = ("user__email", "scheme__name", "explanation_summary")
    readonly_fields = (
        "user",
        "scheme",
        "outcome",
        "scheme_version",
        "rule_version_used",
        "input_snapshot",
        "matched_criteria",
        "unmet_criteria",
        "missing_information",
        "verification_required",
        "explanation_summary",
        "created_at",
    )