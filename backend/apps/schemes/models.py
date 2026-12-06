from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class Scheme(models.Model):
    class SchemeLevel(models.TextChoices):
        CENTRAL = "CENTRAL", "Central Government"
        STATE = "STATE", "State Government"

    class PublicationStatus(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        IN_REVIEW = "IN_REVIEW", "In Review"
        PUBLISHED = "PUBLISHED", "Published"
        ARCHIVED = "ARCHIVED", "Archived"

    name = models.CharField(max_length=200, unique=True)
    slug = models.SlugField(max_length=120, unique=True)#URL safe identifier for the scheme, used in URLs
    short_name = models.CharField(max_length=80, blank=True)

    scheme_level = models.CharField(
        max_length=20,
        choices=SchemeLevel.choices,
        default=SchemeLevel.CENTRAL,
    )
    state = models.CharField(
        max_length=100,
        blank=True,
        help_text="Leave blank for all-India schemes, or set state (e.g. Odisha).",
    )
    department = models.CharField(max_length=200, blank=True)

    description = models.TextField()
    benefits = models.TextField(blank=True)
    eligibility_criteria = models.TextField(blank=True)
    required_documents = models.TextField(blank=True)
    application_process = models.TextField(blank=True)

    official_source_url = models.URLField(max_length=500, blank=True)
    effective_date = models.DateField(null=True, blank=True)
    last_verified_at = models.DateField(null=True, blank=True)

    version = models.PositiveIntegerField(default=1)
    publication_status = models.CharField(
        max_length=20,
        choices=PublicationStatus.choices,
        default=PublicationStatus.DRAFT,
    )

    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_schemes",
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        indexes = [
            models.Index(fields=["publication_status", "scheme_level", "state"]),
        ]

    def clean(self):
        super().clean()
        if self.publication_status == self.PublicationStatus.PUBLISHED:
            errors = {}
            if not self.official_source_url:
                errors["official_source_url"] = (
                    "Published schemes must include an official source URL."
                )
            if not self.last_verified_at:
                errors["last_verified_at"] = (
                    "Published schemes must include a last verified date."
                )
            if errors:
                raise ValidationError(errors)

    def __str__(self):
        return f"{self.name} (v{self.version} - {self.publication_status})"


class SchemeDocument(models.Model):
    class DocumentType(models.TextChoices):
        GUIDELINE = "GUIDELINE", "Official Guideline"
        FAQ = "FAQ", "FAQ"
        CHECKLIST = "CHECKLIST", "Document Checklist"
        NOTIFICATION = "NOTIFICATION", "Government Notification"
        FORM_SAMPLE = "FORM_SAMPLE", "Application Form Sample"

    class Language(models.TextChoices):
        ODIA = "od", "Odia"
        HINDI = "hi", "Hindi"
        ENGLISH = "en", "English"

    scheme = models.ForeignKey(
        Scheme,
        on_delete=models.CASCADE,
        related_name="documents",
    )
    title = models.CharField(max_length=255)
    document_type = models.CharField(
        max_length=30,
        choices=DocumentType.choices,
        default=DocumentType.GUIDELINE,
    )
    language = models.CharField(
        max_length=10,
        choices=Language.choices,
        default=Language.ENGLISH,
    )
    source_url = models.URLField(max_length=500, blank=True)
    extracted_text = models.TextField(
        blank=True,
        help_text="Verified text content used later for search and grounded AI answers.",
    )
    last_verified_at = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["scheme", "title"]

    def __str__(self):
        return f"{self.scheme.name} - {self.title} ({self.language})"