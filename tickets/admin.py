from django.contrib import admin

from .models import (
    Category,
    Ticket,
    TicketAttachment,
    TicketComment,
    TicketStatusHistory,
)
from .services import change_status


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active")
    search_fields = ("name",)


class CommentInline(admin.TabularInline):
    model = TicketComment
    extra = 0
    autocomplete_fields = ("author",)


class AttachmentInline(admin.TabularInline):
    model = TicketAttachment
    extra = 0
    autocomplete_fields = ("uploaded_by",)


class StatusHistoryInline(admin.TabularInline):
    model = TicketStatusHistory
    extra = 0
    can_delete = False
    readonly_fields = ("from_status", "to_status", "changed_by", "comment", "changed_at")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = (
        "id", "title", "status", "priority", "category", "assignee", "created_at"
    )
    list_filter = ("status", "priority", "category")
    search_fields = ("title", "description")
    autocomplete_fields = ("author", "assignee", "category")
    list_select_related = ("category", "assignee")
    readonly_fields = ("created_at", "updated_at", "resolved_at", "closed_at")
    inlines = (CommentInline, AttachmentInline, StatusHistoryInline)

    def save_model(self, request, obj, form, change):
        if change and "status" in form.changed_data:
            new_status = obj.status
            obj.status = form.initial["status"]
            super().save_model(request, obj, form, change)
            change_status(obj, request.user, new_status)
        else:
            super().save_model(request, obj, form, change)
