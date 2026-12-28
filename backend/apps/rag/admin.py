from django.contrib import admin

from .models import KnowledgeChunk


@admin.register(KnowledgeChunk)
class KnowledgeChunkAdmin(admin.ModelAdmin):
    list_display = (
        "chunk_key",
        "category",
        "status_flag",
        "scheme",
        "embedding_model",
        "last_verified_at",
        "is_active",
    )
    list_filter = ("category", "embedding_model", "language", "is_active", "scheme")
    search_fields = ("source_title", "status_flag", "content")