import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="EligibilityRule",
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
                ("rule_code", models.CharField(max_length=50, unique=True)),
                (
                    "criterion",
                    models.CharField(
                        choices=[
                            ("residency", "Residency"),
                            ("school_history", "School history"),
                            ("income_bracket", "Annual household income (PHP)"),
                            ("existing_scholarships", "Existing scholarships"),
                        ],
                        max_length=100,
                    ),
                ),
                (
                    "operator",
                    models.CharField(
                        choices=[
                            ("EQUALS", "Equals"),
                            ("NOT_EQUALS", "Not equals"),
                            ("LESS_THAN", "Less than"),
                            ("GREATER_THAN", "Greater than"),
                        ],
                        max_length=12,
                    ),
                ),
                ("threshold_value", models.CharField(max_length=100)),
                ("failure_reason", models.TextField()),
                ("is_active", models.BooleanField(default=True)),
            ],
            options={
                "ordering": ["rule_code"],
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(
                            (
                                "operator__in",
                                ["EQUALS", "NOT_EQUALS", "LESS_THAN", "GREATER_THAN"],
                            )
                        ),
                        name="eligibility_rule_operator_valid",
                    )
                ],
            },
        ),
        migrations.CreateModel(
            name="EligibilityCheck",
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
                    "result",
                    models.CharField(
                        choices=[
                            ("LIKELY_ELIGIBLE", "Likely eligible"),
                            ("LIKELY_NOT_ELIGIBLE", "Likely not eligible"),
                        ],
                        max_length=30,
                    ),
                ),
                ("checked_at", models.DateTimeField(auto_now_add=True)),
                (
                    "user",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="eligibility_checks",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "ordering": ["-checked_at", "-id"],
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(
                            ("result__in", ["LIKELY_ELIGIBLE", "LIKELY_NOT_ELIGIBLE"])
                        ),
                        name="eligibility_check_result_valid",
                    )
                ],
            },
        ),
        migrations.CreateModel(
            name="CheckResultDetail",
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
                ("answer_value", models.CharField(max_length=255)),
                ("passed", models.BooleanField()),
                (
                    "check_record",
                    models.ForeignKey(
                        db_column="check_id",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="details",
                        to="portal.eligibilitycheck",
                    ),
                ),
                (
                    "rule",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="check_details",
                        to="portal.eligibilityrule",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        fields=("check_record", "rule"),
                        name="unique_check_result_detail_per_rule",
                    )
                ],
            },
        ),
        migrations.CreateModel(
            name="FAQ",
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
                ("question", models.TextField()),
                ("answer", models.TextField()),
                ("is_published", models.BooleanField(default=False)),
                (
                    "updated_by",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="updated_faqs",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "verbose_name": "FAQ",
                "verbose_name_plural": "FAQs",
                "ordering": ["-is_published", "id"],
            },
        ),
    ]
