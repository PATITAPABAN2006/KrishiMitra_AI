from django.conf import settings
from django.db import models

from apps.schemes.models import Scheme


class SchemeEligibilityRule(models.Model):
    class Operator(models.TextChoices):
        EQ = "EQ", "Equals"
        NEQ = "NEQ", "Not Equals"
        GT = "GT", "Greater Than"
        GTE = "GTE", "Greater Than or Equal"
        LT = "LT", "Less Than"
        LTE = "LTE", "Less Than or Equal"
        IN = "IN", "In List"
        NOT_IN = "NOT_IN", "Not In List"
        IS_TRUE = "IS_TRUE", "Is True"
        IS_FALSE = "IS_FALSE", "Is False"
        NON_EMPTY = "NON_EMPTY", "Is Provided / Non-Empty"

    class RuleCategory(models.TextChoices):
        MANDATORY = "MANDATORY", "Mandatory Criterion"
        VERIFICATION = "VERIFICATION", "Official Verification Check"

    class InputType(models.TextChoices):
        BOOLEAN = "BOOLEAN", "Yes / No"
        NUMBER = "NUMBER", "Number"
        TEXT = "TEXT", "Text"
        CHOICE = "CHOICE", "Choice"
        LIST = "LIST", "List"

    scheme = models.ForeignKey(
        Scheme,
        on_delete=models.CASCADE,
        related_name="eligibility_rules",
    )
    rule_code = models.CharField(max_length=80)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)

    rule_group = models.CharField(
        max_length=60,
        blank=True,
        default="",
        help_text=(
            "Optional track name (e.g. 'small_marginal' or 'landless'). "
            "Leave blank for rules required for all applicants."
        ),
    )

    field_name = models.CharField(max_length=80)
    operator = models.CharField(max_length=20, choices=Operator.choices)
    expected_value = models.JSONField(null=True, blank=True)

    rule_category = models.CharField(
        max_length=20,
        choices=RuleCategory.choices,
        default=RuleCategory.MANDATORY,
    )
    input_type = models.CharField(
        max_length=20,
        choices=InputType.choices,
        default=InputType.TEXT,
    )
    question_prompt = models.CharField(max_length=300, blank=True)

    pass_message = models.CharField(max_length=300, blank=True)
    fail_message = models.CharField(max_length=300, blank=True)
    missing_message = models.CharField(max_length=300, blank=True)

    rule_version = models.PositiveIntegerField(default=1)
    effective_from = models.DateField(null=True, blank=True)
    display_order = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["scheme", "display_order", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["scheme", "rule_code", "rule_version"],
                name="unique_scheme_rule_version",
            )
        ]

    def __str__(self):
        group_suffix = f" [{self.rule_group}]" if self.rule_group else ""
        return f"{self.scheme.short_name or self.scheme.name}: {self.title}{group_suffix}"


class EligibilityAssessment(models.Model):
    class Outcome(models.TextChoices):
        PRELIMINARY_ELIGIBLE = "PRELIMINARY_ELIGIBLE", "Preliminary Eligible"
        PRELIMINARY_INELIGIBLE = "PRELIMINARY_INELIGIBLE", "Preliminary Ineligible"
        INSUFFICIENT_INFORMATION = (
            "INSUFFICIENT_INFORMATION",
            "Insufficient Information",
        )
        OFFICIAL_VERIFICATION_REQUIRED = (
            "OFFICIAL_VERIFICATION_REQUIRED",
            "Official Verification Required",
        )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="eligibility_assessments",
    )
    scheme = models.ForeignKey(
        Scheme,
        on_delete=models.CASCADE,
        related_name="eligibility_assessments",
    )
    outcome = models.CharField(max_length=40, choices=Outcome.choices)
    scheme_version = models.PositiveIntegerField(default=1)
    rule_version_used = models.PositiveIntegerField(default=1)

    input_snapshot = models.JSONField(default=dict)
    matched_criteria = models.JSONField(default=list)
    unmet_criteria = models.JSONField(default=list)
    missing_information = models.JSONField(default=list)
    verification_required = models.JSONField(default=list)
    explanation_summary = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "scheme", "-created_at"]),
        ]

    def __str__(self):
        return f"{self.user.email} -> {self.scheme.slug}: {self.outcome}"