from django.contrib import admin

from .models import Ticket


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = (
        "id", "title", "status", "priority", "author", "assignee", "created_at"
    )
    list_filter = ("status", "priority")
    search_fields = ("title", "description")
    autocomplete_fields = ("author", "assignee")
    list_select_related = ("author", "assignee")
    readonly_fields = ("created_at", "updated_at", "resolved_at")