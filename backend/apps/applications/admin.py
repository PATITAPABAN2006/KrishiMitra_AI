from django.contrib import admin

from .models import ApplicationDraft, ApplicationStep, ApplicationTemplate, QuickFillToken


class ApplicationStepInline(admin.TabularInline):
    model = ApplicationStep
    extra = 0
    ordering = ("step_number",)


@admin.register(ApplicationTemplate)
class ApplicationTemplateAdmin(admin.ModelAdmin):
    list_display = ("title", "scheme", "version", "estimated_minutes", "is_active", "last_verified_at")
    list_filter = ("is_active",)
    inlines = [ApplicationStepInline]


@admin.register(ApplicationDraft)
class ApplicationDraftAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "scheme", "status", "completion_percent", "updated_at")
    list_filter = ("status", "scheme")
    readonly_fields = ("id", "completion_percent", "created_at", "updated_at")


@admin.register(QuickFillToken)
class QuickFillTokenAdmin(admin.ModelAdmin):
    list_display = ("id", "draft", "short_hash", "expires_at", "revoked_at", "access_count")
    readonly_fields = ("id", "draft", "token_hash", "expires_at", "revoked_at", "access_count", "last_accessed_at", "created_at")

    @admin.display(description="Token Hash")
    def short_hash(self, obj):
        return f"{obj.token_hash[:12]}..."

    def has_add_permission(self, request):
        return False