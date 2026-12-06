from django.contrib import admin
from django.utils import timezone

from .models import Scheme, SchemeDocument


class SchemeDocumentInline(admin.TabularInline):
    model = SchemeDocument
    extra = 1
    fields = (
        "title",
        "document_type",
        "language",
        "source_url",
        "last_verified_at",
        "is_active",
    )


@admin.register(Scheme)
class SchemeAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "scheme_level",
        "state",
        "publication_status",
        "version",
        "last_verified_at",
        "approved_by",
    )
    list_filter = ("publication_status", "scheme_level", "state")
    search_fields = ("name", "short_name", "slug", "department", "description")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("approved_by", "approved_at", "created_at", "updated_at")
    inlines = [SchemeDocumentInline]

    def save_model(self, request, obj, form, change):
        if obj.publication_status == Scheme.PublicationStatus.PUBLISHED:
            if not obj.approved_by or (
                change and "publication_status" in form.changed_data
            ):
                obj.approved_by = request.user
                obj.approved_at = timezone.now()
        elif obj.publication_status in {
            Scheme.PublicationStatus.DRAFT,
            Scheme.PublicationStatus.IN_REVIEW,
        }:
            obj.approved_by = None
            obj.approved_at = None

        super().save_model(request, obj, form, change)


@admin.register(SchemeDocument)
class SchemeDocumentAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "scheme",
        "document_type",
        "language",
        "last_verified_at",
        "is_active",
    )
    list_filter = ("document_type", "language", "is_active")
    search_fields = ("title", "scheme__name", "extracted_text")