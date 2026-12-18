from django.contrib import admin

from .models import AuditEvent, ConversationEntry, Ticket


class ConversationEntryInline(admin.TabularInline):
    model = ConversationEntry
    extra = 0
    readonly_fields = ["created_at"]


class AuditEventInline(admin.TabularInline):
    model = AuditEvent
    extra = 0
    readonly_fields = ["actor", "action", "from_value", "to_value", "created_at"]
    can_delete = False


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ["id", "subject", "organization", "status", "priority", "assignee"]
    list_filter = ["organization", "status", "priority", "category"]
    search_fields = ["subject", "description", "requester__email"]
    inlines = [ConversationEntryInline, AuditEventInline]
