from datetime import date
from decimal import Decimal

import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def migrate_existing_records_to_sdd(apps, schema_editor):
    AcademicTerm = apps.get_model("allowances", "AcademicTerm")
    AllowanceRecord = apps.get_model("allowances", "AllowanceRecord")
    StatusUpdate = apps.get_model("allowances", "StatusUpdate")

    status_map = {
        "pending": "awaiting_billing",
        "verifying": "awaiting_billing",
        "on_hold": "awaiting_billing",
        "approved": "in_queue",
        "ready": "for_release",
        "released": "released",
    }
    sem_map = {"1st": "1st", "2nd": "2nd", "summer": "Summer", "Summer": "Summer"}

    queue_counters = {}
    for record in AllowanceRecord.objects.all().order_by("id"):
        sem = sem_map.get(record.semester, "1st")
        year = record.academic_year or "2025-2026"
        start_year = int(year.split("-")[0]) if "-" in year else 2025
        term, _ = AcademicTerm.objects.get_or_create(
            school_year=year,
            semester=sem,
            defaults={
                "start_date": date(start_year, 8, 1),
                "end_date": date(start_year, 12, 20),
            },
        )
        new_status = status_map.get(record.status, "awaiting_billing")
        record.term = term
        record.status = new_status
        if new_status == "in_queue":
            next_pos = queue_counters.get(term.id, 0) + 1
            queue_counters[term.id] = next_pos
            record.queue_position = next_pos
        else:
            record.queue_position = None
        record.save(update_fields=["term", "status", "queue_position"])

    for entry in StatusUpdate.objects.all():
        mapped = status_map.get(entry.status, "awaiting_billing")
        entry.old_status = mapped
        entry.new_status = mapped
        entry.save(update_fields=["old_status", "new_status"])


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0003_sdd_school_and_profile"),
        ("allowances", "0002_allowance_constraints"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="AcademicTerm",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "school_year",
                    models.CharField(
                        max_length=20,
                        validators=[
                            django.core.validators.RegexValidator(
                                "^[0-9]{4}-[0-9]{4}$",
                                "Enter the school year like 2025-2026.",
                            )
                        ],
                    ),
                ),
                (
                    "semester",
                    models.CharField(
                        choices=[
                            ("1st", "1st Semester"),
                            ("2nd", "2nd Semester"),
                            ("Summer", "Summer"),
                        ],
                        max_length=20,
                    ),
                ),
                ("start_date", models.DateField()),
                ("end_date", models.DateField()),
            ],
            options={
                "ordering": ["-start_date", "-id"],
            },
        ),
        migrations.AddConstraint(
            model_name="academicterm",
            constraint=models.UniqueConstraint(
                fields=("school_year", "semester"),
                name="unique_academic_term_year_semester",
            ),
        ),
        migrations.AddConstraint(
            model_name="academicterm",
            constraint=models.CheckConstraint(
                condition=models.Q(("semester__in", ["1st", "2nd", "Summer"])),
                name="academic_term_semester_valid",
            ),
        ),
        migrations.AddConstraint(
            model_name="academicterm",
            constraint=models.CheckConstraint(
                condition=models.Q(("end_date__gte", models.F("start_date"))),
                name="academic_term_dates_valid",
            ),
        ),
        migrations.CreateModel(
            name="BillingSubmission",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        choices=[("pending", "Pending"), ("submitted", "Submitted")],
                        default="pending",
                        max_length=20,
                    ),
                ),
                ("due_date", models.DateField()),
                ("submitted_date", models.DateField(blank=True, null=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "school",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="billing_submissions",
                        to="accounts.school",
                    ),
                ),
                (
                    "term",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="billing_submissions",
                        to="allowances.academicterm",
                    ),
                ),
                (
                    "updated_by",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="updated_billing_submissions",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "ordering": ["-term__start_date", "due_date"],
            },
        ),
        migrations.AddConstraint(
            model_name="billingsubmission",
            constraint=models.UniqueConstraint(
                fields=("school", "term"),
                name="unique_billing_per_school_term",
                violation_error_message="This school already has a billing submission for that term.",
            ),
        ),
        migrations.AddConstraint(
            model_name="billingsubmission",
            constraint=models.CheckConstraint(
                condition=models.Q(("status__in", ["pending", "submitted"])),
                name="billing_status_valid",
            ),
        ),
        migrations.AddConstraint(
            model_name="billingsubmission",
            constraint=models.CheckConstraint(
                condition=models.Q(("status", "pending"))
                | (
                    models.Q(("status", "submitted"))
                    & models.Q(("submitted_date__isnull", False))
                ),
                name="billing_submitted_requires_date",
            ),
        ),
        migrations.CreateModel(
            name="Notification",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("message", models.TextField()),
                ("is_read", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "claim",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="notifications",
                        to="allowances.allowancerecord",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="notifications",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "ordering": ["-created_at", "-id"],
            },
        ),
        migrations.RemoveConstraint(
            model_name="allowancerecord",
            name="unique_allowance_per_scholar_term",
        ),
        migrations.RemoveConstraint(
            model_name="allowancerecord",
            name="allowance_status_valid",
        ),
        migrations.RemoveConstraint(
            model_name="allowancerecord",
            name="allowance_semester_valid",
        ),
        migrations.RemoveConstraint(
            model_name="allowancerecord",
            name="allowance_academic_year_format",
        ),
        migrations.RemoveConstraint(
            model_name="statusupdate",
            name="status_update_status_valid",
        ),
        migrations.AddField(
            model_name="allowancerecord",
            name="term",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="allowance_records",
                to="allowances.academicterm",
            ),
        ),
        migrations.AddField(
            model_name="allowancerecord",
            name="queue_position",
            field=models.PositiveIntegerField(
                blank=True,
                null=True,
                validators=[
                    django.core.validators.MinValueValidator(
                        1, message="Queue position must be a positive integer."
                    )
                ],
            ),
        ),
        migrations.AlterField(
            model_name="allowancerecord",
            name="reference_number",
            field=models.CharField(editable=False, max_length=50, unique=True),
        ),
        migrations.AlterField(
            model_name="allowancerecord",
            name="amount",
            field=models.DecimalField(
                decimal_places=2,
                default=Decimal("10000.00"),
                max_digits=10,
                validators=[
                    django.core.validators.MinValueValidator(
                        Decimal("1.00"), message="Amount must be at least PHP 1.00."
                    ),
                    django.core.validators.MaxValueValidator(
                        Decimal("50000.00"),
                        message="Amount cannot be more than PHP 50,000.00.",
                    ),
                ],
            ),
        ),
        migrations.AlterField(
            model_name="allowancerecord",
            name="status",
            field=models.CharField(
                choices=[
                    ("awaiting_billing", "Awaiting billing"),
                    ("in_queue", "In queue"),
                    ("for_release", "For release"),
                    ("released", "Released"),
                ],
                default="awaiting_billing",
                max_length=30,
            ),
        ),
        migrations.AddField(
            model_name="statusupdate",
            name="old_status",
            field=models.CharField(
                choices=[
                    ("awaiting_billing", "Awaiting billing"),
                    ("in_queue", "In queue"),
                    ("for_release", "For release"),
                    ("released", "Released"),
                ],
                default="awaiting_billing",
                max_length=30,
            ),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="statusupdate",
            name="new_status",
            field=models.CharField(
                choices=[
                    ("awaiting_billing", "Awaiting billing"),
                    ("in_queue", "In queue"),
                    ("for_release", "For release"),
                    ("released", "Released"),
                ],
                default="awaiting_billing",
                max_length=30,
            ),
            preserve_default=False,
        ),
        migrations.RunPython(migrate_existing_records_to_sdd, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="allowancerecord",
            name="term",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="allowance_records",
                to="allowances.academicterm",
            ),
        ),
        migrations.RemoveField(
            model_name="allowancerecord",
            name="academic_year",
        ),
        migrations.RemoveField(
            model_name="allowancerecord",
            name="semester",
        ),
        migrations.RemoveField(
            model_name="statusupdate",
            name="status",
        ),
        migrations.AlterModelOptions(
            name="allowancerecord",
            options={"ordering": ["-term__start_date", "-created_at", "-id"]},
        ),
        migrations.AddConstraint(
            model_name="allowancerecord",
            constraint=models.UniqueConstraint(
                fields=("scholar", "term"),
                name="unique_allowance_per_scholar_term",
                violation_error_message="This scholar already has an allowance claim for that academic term.",
            ),
        ),
        migrations.AddConstraint(
            model_name="allowancerecord",
            constraint=models.UniqueConstraint(
                condition=models.Q(("queue_position__isnull", False)),
                fields=("term", "queue_position"),
                name="unique_queue_position_per_term",
                violation_error_message="That queue position is already assigned for this academic term.",
            ),
        ),
        migrations.AddConstraint(
            model_name="allowancerecord",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    (
                        "status__in",
                        ["awaiting_billing", "in_queue", "for_release", "released"],
                    )
                ),
                name="allowance_status_valid",
            ),
        ),
        migrations.AddConstraint(
            model_name="allowancerecord",
            constraint=models.CheckConstraint(
                condition=models.Q(("queue_position__gte", 1), ("status", "in_queue"))
                | (
                    ~models.Q(("status", "in_queue"))
                    & models.Q(("queue_position__isnull", True))
                ),
                name="allowance_queue_position_matches_status",
            ),
        ),
        migrations.AddConstraint(
            model_name="statusupdate",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    (
                        "old_status__in",
                        ["awaiting_billing", "in_queue", "for_release", "released"],
                    )
                ),
                name="status_update_old_status_valid",
            ),
        ),
        migrations.AddConstraint(
            model_name="statusupdate",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    (
                        "new_status__in",
                        ["awaiting_billing", "in_queue", "for_release", "released"],
                    )
                ),
                name="status_update_new_status_valid",
            ),
        ),
    ]
