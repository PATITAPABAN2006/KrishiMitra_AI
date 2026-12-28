from django.db import models

from apps.schemes.models import Scheme


class KnowledgeChunk(models.Model):
    """Verified text chunk or structured Fix-It Card for Hybrid RAG (BM25 + Dense + RRF)."""

    class Category(models.TextChoices):
        SCHEME_INFO = "SCHEME_INFO", "Scheme Information"
        TROUBLESHOOTING = "TROUBLESHOOTING", "Installment / Rejection Fix-It"

    scheme = models.ForeignKey(
        Scheme,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="knowledge_chunks",
    )
    chunk_key = models.CharField(max_length=160, unique=True)
    category = models.CharField(
        max_length=25,
        choices=Category.choices,
        default=Category.SCHEME_INFO,
    )
    status_flag = models.CharField(
        max_length=50,
        blank=True,
        default="",
        help_text="e.g. E_KYC_PENDING, LAND_SEEDING_NO, NPCI_DBT_INACTIVE.",
    )
    source_title = models.CharField(max_length=255)
    language = models.CharField(max_length=10, default="en")
    content = models.TextField()

    reason_od = models.TextField(blank=True, default="")
    where_to_visit = models.CharField(max_length=255, blank=True, default="")
    documents_to_carry = models.JSONField(default=list, blank=True)

    official_source_url = models.URLField(max_length=500, blank=True, default="")
    last_verified_at = models.DateField(null=True, blank=True)

    embedding = models.JSONField(default=list, blank=True)
    embedding_model = models.CharField(max_length=60, blank=True, default="mock")
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["category", "source_title", "chunk_key"]
        indexes = [
            models.Index(fields=["category", "is_active"]),
            models.Index(fields=["status_flag"]),
        ]

    def __str__(self) -> str:
        return f"[{self.category}] {self.source_title} ({self.status_flag or self.chunk_key})"