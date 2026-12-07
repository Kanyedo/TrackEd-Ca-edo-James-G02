import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0002_profile_constraints"),
    ]

    operations = [
        migrations.CreateModel(
            name="School",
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
                ("school_name", models.CharField(max_length=255, unique=True)),
                ("is_active", models.BooleanField(default=True)),
                (
                    "contact_person",
                    models.CharField(blank=True, default="", max_length=150),
                ),
            ],
            options={
                "ordering": ["school_name"],
            },
        ),
        migrations.RemoveConstraint(
            model_name="accountprofile",
            name="account_profile_role_valid",
        ),
        migrations.AlterField(
            model_name="accountprofile",
            name="role",
            field=models.CharField(
                choices=[
                    ("student", "Student"),
                    ("staff", "CCCSP Staff"),
                    ("admin", "System Administrator"),
                ],
                default="student",
                max_length=10,
            ),
        ),
        migrations.AddField(
            model_name="accountprofile",
            name="course",
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AddField(
            model_name="accountprofile",
            name="reference_number",
            field=models.CharField(blank=True, max_length=50, null=True, unique=True),
        ),
        migrations.AddField(
            model_name="accountprofile",
            name="school",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="student_profiles",
                to="accounts.school",
            ),
        ),
        migrations.AddField(
            model_name="accountprofile",
            name="year_level",
            field=models.PositiveSmallIntegerField(
                blank=True,
                null=True,
                validators=[
                    django.core.validators.MinValueValidator(1),
                    django.core.validators.MaxValueValidator(6),
                ],
            ),
        ),
        migrations.AddConstraint(
            model_name="accountprofile",
            constraint=models.CheckConstraint(
                condition=models.Q(("role__in", ["student", "staff", "admin"])),
                name="account_profile_role_valid",
            ),
        ),
        migrations.AddConstraint(
            model_name="accountprofile",
            constraint=models.CheckConstraint(
                condition=models.Q(("year_level__isnull", True))
                | (models.Q(("year_level__gte", 1)) & models.Q(("year_level__lte", 6))),
                name="account_profile_year_level_valid",
            ),
        ),
    ]
