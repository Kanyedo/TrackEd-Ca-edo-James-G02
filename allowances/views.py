from functools import wraps
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from accounts.views import is_staff_or_admin

from .forms import AllowanceRecordForm, BillingSubmissionForm, ReferenceLookupForm
from .models import AcademicTerm, AllowanceRecord, BillingSubmission, Notification

PAGE_SIZE = 10


def is_staff_user(user):
    return is_staff_or_admin(user)


def staff_required(view):
    """BR-05: Only logged-in CCCSP staff or admin accounts may use the view."""

    @wraps(view)
    @login_required
    def wrapped(request, *args, **kwargs):
        if not is_staff_user(request.user):
            messages.error(request, "Only CCCSP staff or administrators can do that.")
            return redirect("allowances:list")
        return view(request, *args, **kwargs)

    return wrapped


def visible_records(user):
    """Staff/admin see every record; students see only their own (BR-07)."""
    records = AllowanceRecord.objects.select_related(
        "scholar", "scholar__account_profile__school", "term", "created_by"
    )
    if is_staff_user(user):
        return records
    return records.filter(scholar=user)


@login_required
@require_GET
def record_list(request):
    staff = is_staff_user(request.user)
    records = visible_records(request.user)

    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    if status in AllowanceRecord.Status.values:
        records = records.filter(status=status)
    else:
        status = ""
    if query:
        match = Q(reference_number__icontains=query) | Q(term__school_year__icontains=query)
        if staff:
            match |= (
                Q(scholar__username__icontains=query)
                | Q(scholar__first_name__icontains=query)
                | Q(scholar__last_name__icontains=query)
                | Q(scholar__account_profile__reference_number__icontains=query)
            )
        records = records.filter(match)

    page_obj = Paginator(records, PAGE_SIZE).get_page(request.GET.get("page"))
    params = {key: value for key, value in (("q", query), ("status", status)) if value}
    return render(
        request,
        "allowances/list.html",
        {
            "page_obj": page_obj,
            "q": query,
            "status": status,
            "statuses": AllowanceRecord.Status.choices,
            "is_staff": staff,
            "querystring": urlencode(params),
        },
    )


@login_required
@require_GET
def record_detail(request, pk):
    record = get_object_or_404(visible_records(request.user), pk=pk)
    billing = record.school_billing()
    profile = getattr(record.scholar, "account_profile", None)
    return render(
        request,
        "allowances/detail.html",
        {
            "record": record,
            "billing": billing,
            "student_school": profile.school if profile else None,
            "student_reference": profile.reference_number if profile else None,
            "history": record.status_updates.select_related("changed_by"),
            "steps": record.progress_steps(),
            "is_staff": is_staff_user(request.user),
        },
    )


@staff_required
@require_http_methods(["GET", "POST"])
def record_create(request):
    form = AllowanceRecordForm(request.POST if request.method == "POST" else None)
    if request.method == "POST":
        if form.is_valid():
            try:
                with transaction.atomic():
                    record = form.save(commit=False)
                    record.created_by = request.user
                    record.status = AllowanceRecord.Status.AWAITING_BILLING
                    record.queue_position = None
                    record.save()
                    record.log_status(
                        request.user,
                        old_status=AllowanceRecord.Status.AWAITING_BILLING,
                        remarks="Allowance claim created.",
                    )
            except IntegrityError:
                form.add_error(
                    None,
                    "This scholar already has an allowance claim for that academic term.",
                )
            else:
                messages.success(
                    request,
                    f"Allowance claim {record.reference_number} was created.",
                )
                return redirect("allowances:detail", pk=record.pk)
        messages.error(request, "Please correct the errors below.")
    return render(request, "allowances/form.html", {"form": form, "mode": "create"})


@staff_required
@require_http_methods(["GET", "POST"])
def record_update(request, pk):
    record = get_object_or_404(
        AllowanceRecord.objects.select_related("scholar", "term"), pk=pk
    )
    if record.is_locked:
        messages.error(
            request, "Released allowances are locked and can no longer be edited."
        )
        return redirect("allowances:detail", pk=record.pk)

    old_status = record.status
    form = AllowanceRecordForm(
        request.POST if request.method == "POST" else None, instance=record
    )
    if request.method == "POST":
        if form.is_valid():
            try:
                with transaction.atomic():
                    current = AllowanceRecord.objects.select_for_update().get(pk=record.pk)
                    if current.status != old_status or current.is_locked:
                        messages.error(
                            request,
                            "This record was changed by someone else while you were "
                            "editing it. Please review it and try again.",
                        )
                        return redirect("allowances:detail", pk=record.pk)
                    updated = form.save()
                    if updated.status != old_status:
                        updated.log_status(
                            request.user,
                            old_status=old_status,
                            remarks=updated.remarks,
                        )
            except IntegrityError:
                form.add_error(
                    "queue_position",
                    "That queue position is already assigned for this academic term.",
                )
            else:
                messages.success(
                    request, f"Allowance claim {updated.reference_number} was updated."
                )
                return redirect("allowances:detail", pk=updated.pk)
        messages.error(request, "Please correct the errors below.")
    return render(
        request,
        "allowances/form.html",
        {"form": form, "mode": "update", "record": record},
    )


@staff_required
@require_http_methods(["GET", "POST"])
def record_delete(request, pk):
    """GET shows a confirmation page; only POST deletes."""
    record = get_object_or_404(AllowanceRecord.objects.select_related("scholar", "term"), pk=pk)
    not_deletable = "Only claims still in Awaiting billing can be deleted."
    if not record.can_delete:
        messages.error(request, not_deletable)
        return redirect("allowances:detail", pk=record.pk)
    if request.method == "POST":
        reference = record.reference_number
        with transaction.atomic():
            current = AllowanceRecord.objects.select_for_update().get(pk=record.pk)
            if not current.can_delete:
                messages.error(request, not_deletable)
                return redirect("allowances:detail", pk=record.pk)
            current.delete()
        messages.success(request, f"Allowance claim {reference} was deleted.")
        return redirect("allowances:list")
    return render(request, "allowances/confirm_delete.html", {"record": record})


@login_required
@require_http_methods(["GET", "POST"])
def record_lookup(request):
    """F-04 / BR-10: Look up by student profile reference_number (or claim reference) for own records."""
    form = ReferenceLookupForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        ref = form.cleaned_data["reference"]
        qs = visible_records(request.user)
        # Match either claim reference_number OR the owning student's profile reference_number
        record = (
            qs.filter(
                Q(reference_number__iexact=ref)
                | Q(scholar__account_profile__reference_number__iexact=ref)
            )
            .order_by("-term__start_date", "-updated_at")
            .first()
        )
        if record:
            messages.success(request, f"Showing allowance {record.reference_number}.")
            return redirect("allowances:detail", pk=record.pk)
        messages.error(
            request, "No allowance record was found with that reference number."
        )
    return render(request, "allowances/lookup.html", {"form": form})


# ---- Admin Billing Dashboard (F-08, F-09, BR-17..BR-20) ----


@staff_required
@require_GET
def billing_dashboard(request):
    submissions = BillingSubmission.objects.select_related("school", "term", "updated_by")
    term_id = request.GET.get("term", "").strip()
    status = request.GET.get("status", "").strip()
    query = request.GET.get("q", "").strip()

    if term_id.isdigit():
        submissions = submissions.filter(term_id=int(term_id))
    else:
        term_id = ""
    if status in BillingSubmission.Status.values:
        submissions = submissions.filter(status=status)
    else:
        status = ""
    if query:
        submissions = submissions.filter(school__school_name__icontains=query)

    # BR-20: sort descending by days late, then pending first, then due date
    rows = list(submissions)
    rows.sort(
        key=lambda s: (
            -s.days_late,
            0 if s.status == BillingSubmission.Status.PENDING else 1,
            s.due_date,
            s.school.school_name,
        )
    )
    return render(
        request,
        "allowances/billing_dashboard.html",
        {
            "submissions": rows,
            "terms": AcademicTerm.objects.all(),
            "selected_term": term_id,
            "status": status,
            "statuses": BillingSubmission.Status.choices,
            "q": query,
            "pending_count": sum(
                1 for r in rows if r.status == BillingSubmission.Status.PENDING
            ),
            "overdue_count": sum(1 for r in rows if r.is_overdue),
        },
    )


@staff_required
@require_http_methods(["GET", "POST"])
def billing_create(request):
    form = BillingSubmissionForm(request.POST if request.method == "POST" else None)
    if request.method == "POST":
        if form.is_valid():
            try:
                with transaction.atomic():
                    sub = form.save(commit=False)
                    sub.updated_by = request.user
                    sub.save()
            except IntegrityError:
                form.add_error(
                    None, "This school already has a billing submission for that term."
                )
            else:
                messages.success(
                    request,
                    f"Billing submission recorded for {sub.school.school_name} ({sub.term}).",
                )
                return redirect("allowances:billing_dashboard")
        messages.error(request, "Please correct the errors below.")
    return render(request, "allowances/billing_form.html", {"form": form, "mode": "create"})


@staff_required
@require_http_methods(["GET", "POST"])
def billing_update(request, pk):
    sub = get_object_or_404(
        BillingSubmission.objects.select_related("school", "term"), pk=pk
    )
    form = BillingSubmissionForm(
        request.POST if request.method == "POST" else None, instance=sub
    )
    if request.method == "POST":
        if form.is_valid():
            with transaction.atomic():
                updated = form.save(commit=False)
                updated.updated_by = request.user
                updated.save()
            messages.success(
                request,
                f"Billing status updated for {updated.school.school_name} ({updated.term}).",
            )
            return redirect("allowances:billing_dashboard")
        messages.error(request, "Please correct the errors below.")
    return render(
        request,
        "allowances/billing_form.html",
        {"form": form, "mode": "update", "submission": sub},
    )


# ---- Student Notifications (F-10, BR-07, BR-16) ----


@login_required
@require_GET
def notification_list(request):
    items = Notification.objects.select_related("claim", "claim__term").filter(
        user=request.user
    )
    return render(
        request,
        "allowances/notifications.html",
        {
            "notifications": items,
            "unread_count": items.filter(is_read=False).count(),
        },
    )


@login_required
@require_POST
def notification_mark_read(request, pk):
    item = get_object_or_404(Notification, pk=pk, user=request.user)
    if not item.is_read:
        item.is_read = True
        item.save(update_fields=["is_read"])
    return redirect("allowances:notifications")


@login_required
@require_POST
def notification_mark_all_read(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    messages.success(request, "All notifications marked as read.")
    return redirect("allowances:notifications")
