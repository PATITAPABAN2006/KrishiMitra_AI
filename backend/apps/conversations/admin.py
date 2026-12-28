from django.contrib import admin

from .models import Conversation, Message


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    readonly_fields = ("role", "channel", "language", "content", "pii_detected", "metadata", "created_at")
    can_delete = False


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "title", "language", "updated_at")
    list_filter = ("language",)
    search_fields = ("user__email", "title")
    inlines = [MessageInline]