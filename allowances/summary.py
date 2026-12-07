from django.db.models import Count

from .models import AllowanceRecord, BillingSubmission, Notification


def student_summary(user):
    """Summary data shown on the student dashboard."""
    records = AllowanceRecord.objects.select_related("term").filter(scholar=user)
    latest = records.order_by("-updated_at", "-id").first()
    billing = latest.school_billing() if latest else None
    unread = Notification.objects.filter(user=user, is_read=False).count()
    return {
        "total": records.count(),
        "latest": latest,
        "billing": billing,
        "unread_notifications": unread,
    }


def staff_summary():
    """Per-status counts shown on the staff dashboard."""
    counts = dict(
        AllowanceRecord.objects.order_by().values_list("status").annotate(n=Count("id"))
    )
    rows = [
        {"value": value, "label": label, "count": counts.get(value, 0)}
        for value, label in AllowanceRecord.Status.choices
    ]
    return {"total": sum(counts.values()), "rows": rows}


def billing_summary():
    """Partner school billing overview sorted descending by days late (BR-20)."""
    submissions = list(
        BillingSubmission.objects.select_related("school", "term", "updated_by")
    )
    pending_count = sum(
        1 for s in submissions if s.status == BillingSubmission.Status.PENDING
    )
    overdue = [s for s in submissions if s.is_overdue]
    overdue.sort(key=lambda s: (-s.days_late, s.due_date, s.school.school_name))
    return {
        "total": len(submissions),
        "pending_count": pending_count,
        "overdue_count": len(overdue),
        "top_overdue": overdue[:5],
    }
