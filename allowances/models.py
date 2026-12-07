from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.utils import timezone
from django.utils.crypto import get_random_string

from accounts.models import School

REFERENCE_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
MIN_AMOUNT = Decimal("1.00")
MAX_AMOUNT = Decimal("50000.00")
ACADEMIC_YEAR_REGEX = r"^[0-9]{4}-[0-9]{4}$"


class AcademicTerm(models.Model):
    """SDD Table 4: Academic years and semesters framing claims and billing cycles."""

    class Semester(models.TextChoices):
        FIRST = "1st", "1st Semester"
        SECOND = "2nd", "2nd Semester"
        SUMMER = "Summer", "Summer"

    school_year = models.CharField(
        max_length=20,
        validators=[
            RegexValidator(ACADEMIC_YEAR_REGEX, "Enter the school year like 2025-2026.")
        ],
    )
    semester = models.CharField(max_length=20, choices=Semester.choices)
    start_date = models.DateField()
    end_date = models.DateField()

    class Meta:
        ordering = ["-start_date", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["school_year", "semester"],
                name="unique_academic_term_year_semester",
            ),
            models.CheckConstraint(
                condition=models.Q(semester__in=["1st", "2nd", "Summer"]),
                name="academic_term_semester_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(end_date__gte=models.F("start_date")),
                name="academic_term_dates_valid",
            ),
        ]

    def __str__(self):
        return f"{self.school_year} · {self.get_semester_display()}"

    @classmethod
    def current(cls):
        today = timezone.localdate()
        return (
            cls.objects.filter(start_date__lte=today, end_date__gte=today).first()
            or cls.objects.first()
        )


class BillingSubmission(models.Model):
    """SDD Table 6: Partner school billing document submissions per academic term."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SUBMITTED = "submitted", "Submitted"

    school = models.ForeignKey(
        School,
        on_delete=models.PROTECT,
        related_name="billing_submissions",
    )
    term = models.ForeignKey(
        AcademicTerm,
        on_delete=models.PROTECT,
        related_name="billing_submissions",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="updated_billing_submissions",
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING
    )
    due_date = models.DateField()
    submitted_date = models.DateField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-term__start_date", "due_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["school", "term"],
                name="unique_billing_per_school_term",
                violation_error_message="This school already has a billing submission for that term.",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["pending", "submitted"]),
                name="billing_status_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(status="pending")
                | (models.Q(status="submitted") & models.Q(submitted_date__isnull=False)),
                name="billing_submitted_requires_date",
            ),
        ]

    def __str__(self):
        return f"{self.school.school_name} ({self.term}) - {self.get_status_display()}"

    @property
    def days_late(self):
        """BR-19: GREATEST(0, DATEDIFF(COALESCE(submitted_date, CURRENT_DATE), due_date))."""
        reference_date = self.submitted_date or timezone.localdate()
        return max(0, (reference_date - self.due_date).days)

    @property
    def is_overdue(self):
        return self.days_late > 0

    def clean(self):
        super().clean()
        if self.status == self.Status.SUBMITTED and not self.submitted_date:
            raise ValidationError(
                {"submitted_date": "A submission date is required when billing status is Submitted."}
            )
        if self.status == self.Status.PENDING:
            self.submitted_date = None


class AllowanceRecord(models.Model):
    """SDD Table 5 (ALLOWANCE_CLAIM): One scholar's allowance claim per academic term."""

    class Status(models.TextChoices):
        AWAITING_BILLING = "awaiting_billing", "Awaiting billing"
        IN_QUEUE = "in_queue", "In queue"
        FOR_RELEASE = "for_release", "For release"
        RELEASED = "released", "Released"

    FLOW = (
        Status.AWAITING_BILLING,
        Status.IN_QUEUE,
        Status.FOR_RELEASE,
        Status.RELEASED,
    )

    # BR-12: strictly forward-only transitions in FLOW order.
    TRANSITIONS = {
        Status.AWAITING_BILLING: (
            Status.AWAITING_BILLING,
            Status.IN_QUEUE,
            Status.FOR_RELEASE,
            Status.RELEASED,
        ),
        Status.IN_QUEUE: (Status.IN_QUEUE, Status.FOR_RELEASE, Status.RELEASED),
        Status.FOR_RELEASE: (Status.FOR_RELEASE, Status.RELEASED),
        Status.RELEASED: (Status.RELEASED,),
    }

    reference_number = models.CharField(max_length=50, unique=True, editable=False)
    scholar = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="allowance_records",
    )
    term = models.ForeignKey(
        AcademicTerm,
        on_delete=models.PROTECT,
        related_name="allowance_records",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        editable=False,
        related_name="created_allowance_records",
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("10000.00"),
        validators=[
            MinValueValidator(MIN_AMOUNT, message="Amount must be at least PHP 1.00."),
            MaxValueValidator(MAX_AMOUNT, message="Amount cannot be more than PHP 50,000.00."),
        ],
    )
    status = models.CharField(
        max_length=30, choices=Status.choices, default=Status.AWAITING_BILLING
    )
    queue_position = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1, message="Queue position must be a positive integer.")],
    )
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-term__start_date", "-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["scholar", "term"],
                name="unique_allowance_per_scholar_term",
                violation_error_message="This scholar already has an allowance claim for that academic term.",
            ),
            models.UniqueConstraint(
                fields=["term", "queue_position"],
                condition=models.Q(queue_position__isnull=False),
                name="unique_queue_position_per_term",
                violation_error_message="That queue position is already assigned for this academic term.",
            ),
            models.CheckConstraint(
                condition=models.Q(amount__gte=MIN_AMOUNT) & models.Q(amount__lte=MAX_AMOUNT),
                name="allowance_amount_in_range",
                violation_error_message="Amount must be between PHP 1.00 and PHP 50,000.00.",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status__in=["awaiting_billing", "in_queue", "for_release", "released"]
                ),
                name="allowance_status_valid",
            ),
            # BR-14: queue_position is positive and set ONLY while status is IN_QUEUE.
            models.CheckConstraint(
                condition=(
                    models.Q(status="in_queue", queue_position__gte=1)
                    | (~models.Q(status="in_queue") & models.Q(queue_position__isnull=True))
                ),
                name="allowance_queue_position_matches_status",
            ),
        ]
        indexes = [
            models.Index(fields=["status"], name="allowance_status_idx"),
        ]

    def __str__(self):
        return f"{self.reference_number} ({self.get_status_display()})"

    @property
    def academic_year(self):
        return self.term.school_year

    @property
    def semester(self):
        return self.term.semester

    def save(self, *args, **kwargs):
        if not self.reference_number:
            self.reference_number = self.generate_reference()
        if self.status != self.Status.IN_QUEUE:
            self.queue_position = None
        super().save(*args, **kwargs)

    @classmethod
    def generate_reference(cls):
        year = timezone.now().year
        while True:
            reference = f"CCCSP-{year}-{get_random_string(6, REFERENCE_CHARS)}"
            if not cls.objects.filter(reference_number=reference).exists():
                return reference

    @property
    def is_locked(self):
        return self.status == self.Status.RELEASED

    @property
    def can_delete(self):
        return self.status == self.Status.AWAITING_BILLING

    def allowed_next_statuses(self):
        return self.TRANSITIONS.get(self.status, (self.status,))

    def school_billing(self):
        """Return the BillingSubmission for this scholar's partner school and term, if any."""
        profile = getattr(self.scholar, "account_profile", None)
        if not profile or not profile.school_id:
            return None
        return BillingSubmission.objects.filter(
            school_id=profile.school_id, term_id=self.term_id
        ).first()

    def has_submitted_billing(self):
        billing = self.school_billing()
        return bool(billing and billing.status == BillingSubmission.Status.SUBMITTED)

    def log_status(self, user, old_status, remarks=""):
        """BR-15 & BR-16: Write audit log entry and dispatch student notification."""
        entry = StatusUpdate.objects.create(
            record=self,
            old_status=old_status,
            new_status=self.status,
            remarks=remarks,
            changed_by=user,
        )
        status_label = self.get_status_display()
        queue_note = (
            f" (Queue #{self.queue_position})"
            if self.status == self.Status.IN_QUEUE and self.queue_position
            else ""
        )
        Notification.objects.create(
            user=self.scholar,
            claim=self,
            message=(
                f"Your {self.term} allowance ({self.reference_number}) "
                f"is now {status_label}{queue_note}."
            ),
        )
        return entry

    def progress_steps(self):
        labels = dict(self.Status.choices)
        current_index = list(self.FLOW).index(self.status)
        steps = []
        for index, value in enumerate(self.FLOW):
            if index < current_index:
                state = "done"
            elif index == current_index:
                state = "current"
            else:
                state = "todo"
            steps.append({"value": value, "label": labels[value], "state": state})
        return steps


class StatusUpdate(models.Model):
    """SDD Table 7 (CLAIM_STATUS_LOG): Audit trail of every claim status transition."""

    record = models.ForeignKey(
        AllowanceRecord,
        on_delete=models.CASCADE,
        related_name="status_updates",
    )
    old_status = models.CharField(
        max_length=30, choices=AllowanceRecord.Status.choices
    )
    new_status = models.CharField(
        max_length=30, choices=AllowanceRecord.Status.choices
    )
    remarks = models.TextField(blank=True)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="allowance_status_changes",
    )
    changed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-changed_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(old_status__in=AllowanceRecord.Status.values),
                name="status_update_old_status_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(new_status__in=AllowanceRecord.Status.values),
                name="status_update_new_status_valid",
            ),
        ]

    def __str__(self):
        return f"{self.record.reference_number}: {self.old_status} -> {self.new_status}"


class Notification(models.Model):
    """SDD Table 11 (NOTIFICATION): In-app notifications dispatched on claim status changes."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    claim = models.ForeignKey(
        AllowanceRecord,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"Notification for {self.user.username} ({'read' if self.is_read else 'unread'})"
