import uuid

from django.conf import settings
from django.db import models


class ApplicationTemplate(models.Model):
    scheme = models.OneToOneField(
        "schemes.Scheme",
        on_delete=models.CASCADE,
        related_name="application_template",
    )
    title = models.CharField(max_length=180)
    summary = models.TextField(blank=True, default="")
    official_portal_url = models.URLField(max_length=300, blank=True, default="")
    estimated_minutes = models.PositiveSmallIntegerField(default=5)
    version = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True)
    last_verified_at = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["title"]

    def __str__(self) -> str:
        return f"{self.title} (v{self.version})"


class ApplicationStep(models.Model):
    template = models.ForeignKey(
        ApplicationTemplate,
        on_delete=models.CASCADE,
        related_name="steps",
    )
    step_number = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=160)
    title_od = models.CharField(max_length=180, blank=True, default="")
    title_hi = models.CharField(max_length=180, blank=True, default="")
    instruction = models.TextField(blank=True, default="")
    # List of dicts: {key, label, type, required, prefill_from?, options?, help_text?}
    field_schema = models.JSONField(default=list, blank=True)
    # Physical-only documents (never entered digitally in KrishiMitra AI)
    documents_to_carry = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["template", "step_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["template", "step_number"],
                name="uniq_template_step_number",
            )
        ]

    def __str__(self) -> str:
        return f"{self.template.title} - Step {self.step_number}: {self.title}"


class ApplicationDraft(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        READY_FOR_SUBMISSION = "READY_FOR_SUBMISSION", "Ready for Submission"
        ARCHIVED = "ARCHIVED", "Archived"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="application_drafts",
    )
    scheme = models.ForeignKey(
        "schemes.Scheme",
        on_delete=models.CASCADE,
        related_name="application_drafts",
    )
    template = models.ForeignKey(
        ApplicationTemplate,
        on_delete=models.PROTECT,
        related_name="drafts",
    )
    status = models.CharField(
        max_length=32,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    current_step = models.PositiveSmallIntegerField(default=1)
    # Sanitized non-PII answers ONLY (never Aadhaar, bank account, IFSC, or OTP)
    answers = models.JSONField(default=dict, blank=True)
    checklist_state = models.JSONField(default=dict, blank=True)
    completion_percent = models.PositiveSmallIntegerField(default=0)
    disclaimer_acknowledged = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        return f"Draft {self.scheme.slug} ({self.status} - {self.completion_percent}%)"


class QuickFillToken(models.Model):
    """Stores ONLY SHA-256 hash of a 24h ephemeral cryptographic hand-off token."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    draft = models.ForeignKey(
        ApplicationDraft,
        on_delete=models.CASCADE,
        related_name="quick_fill_tokens",
    )
    token_hash = models.CharField(max_length=64, unique=True, db_index=True)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)
    access_count = models.PositiveIntegerField(default=0)
    last_accessed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"QuickFillToken {self.token_hash[:10]}... (draft={self.draft_id})"