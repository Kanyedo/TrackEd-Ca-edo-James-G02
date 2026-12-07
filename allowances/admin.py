from django.contrib import admin

from .models import AcademicTerm, AllowanceRecord, BillingSubmission, Notification, StatusUpdate


@admin.register(AcademicTerm)
class AcademicTermAdmin(admin.ModelAdmin):
    list_display = ("school_year", "semester", "start_date", "end_date")
    list_filter = ("semester",)
    search_fields = ("school_year",)


@admin.register(BillingSubmission)
class BillingSubmissionAdmin(admin.ModelAdmin):
    list_display = ("school", "term", "status", "due_date", "submitted_date", "days_late", "updated_by")
    list_filter = ("status", "term")
    search_fields = ("school__school_name",)
    list_select_related = ("school", "term", "updated_by")


class StatusUpdateInline(admin.TabularInline):
    model = StatusUpdate
    extra = 0
    readonly_fields = ("old_status", "new_status", "remarks", "changed_by", "changed_at")
    can_delete = False


@admin.register(AllowanceRecord)
class AllowanceRecordAdmin(admin.ModelAdmin):
    list_display = ("reference_number", "scholar", "term", "amount", "status", "queue_position")
    list_filter = ("status", "term")
    search_fields = ("reference_number", "scholar__username", "scholar__first_name", "scholar__last_name")
    readonly_fields = ("reference_number", "created_by", "created_at", "updated_at")
    list_select_related = ("scholar", "term")
    inlines = (StatusUpdateInline,)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("user", "claim", "is_read", "created_at")
    list_filter = ("is_read",)
    list_select_related = ("user", "claim")
