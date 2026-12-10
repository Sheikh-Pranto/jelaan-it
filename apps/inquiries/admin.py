import csv

from django.contrib import admin
from django.http import HttpResponse

from .models import Inquiry


def _csv_safe(value):
    """Prefix risky leading characters to prevent spreadsheet formula injection."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@") else text


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = ("full_name", "email", "phone", "service", "status", "created_at")
    list_filter = ("status", "service", "created_at")
    search_fields = ("full_name", "email", "phone", "message")
    date_hierarchy = "created_at"
    # Customer data is immutable; staff may only change status and notes.
    readonly_fields = (
        "full_name", "email", "phone", "service", "message",
        "ip_address", "user_agent", "created_at", "updated_at",
    )
    fields = readonly_fields + ("status", "internal_notes")
    actions = ["mark_in_progress", "mark_resolved", "export_csv"]

    def has_add_permission(self, request):
        return False  # Inquiries only come from the public form.

    @admin.action(description="Mark selected as in progress")
    def mark_in_progress(self, request, queryset):
        queryset.update(status=Inquiry.Status.IN_PROGRESS)

    @admin.action(description="Mark selected as resolved")
    def mark_resolved(self, request, queryset):
        queryset.update(status=Inquiry.Status.RESOLVED)

    @admin.action(description="Export selected to CSV")
    def export_csv(self, request, queryset):
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="inquiries.csv"'
        writer = csv.writer(response)
        writer.writerow(["Name", "Email", "Phone", "Service", "Message", "Status", "Created"])
        for i in queryset.select_related("service"):
            writer.writerow([
                _csv_safe(i.full_name), _csv_safe(i.email), _csv_safe(i.phone),
                _csv_safe(i.service), _csv_safe(i.message), i.status, i.created_at.isoformat(),
            ])
        return response
