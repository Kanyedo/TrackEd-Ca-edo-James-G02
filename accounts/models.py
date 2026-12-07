from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.utils import timezone
from django.utils.crypto import get_random_string

REFERENCE_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

phone_validator = RegexValidator(
    r"^\+?[0-9][0-9 -]{6,18}[0-9]$",
    "Enter a valid phone number using digits, spaces, or dashes (for example 0917 123 4567).",
)


class School(models.Model):
    """Master list of partner tertiary educational institutions participating in CCCSP."""

    school_name = models.CharField(max_length=255, unique=True)
    is_active = models.BooleanField(default=True)
    contact_person = models.CharField(max_length=150, blank=True, default="")

    class Meta:
        ordering = ["school_name"]

    def __str__(self):
        return self.school_name


class AccountProfile(models.Model):
    class Role(models.TextChoices):
        STUDENT = "student", "Student"
        STAFF = "staff", "CCCSP Staff"
        ADMIN = "admin", "System Administrator"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="account_profile",
    )
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.STUDENT)
    phone_number = models.CharField(max_length=30, blank=True, validators=[phone_validator])
    # SDD STUDENT_PROFILE fields (optional on staff/admin accounts)
    school = models.ForeignKey(
        School,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="student_profiles",
    )
    school_name = models.CharField(max_length=150, blank=True)
    reference_number = models.CharField(max_length=50, unique=True, null=True, blank=True)
    course = models.CharField(max_length=100, blank=True)
    year_level = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(6)],
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(role__in=["student", "staff", "admin"]),
                name="account_profile_role_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(year_level__isnull=True)
                | (models.Q(year_level__gte=1) & models.Q(year_level__lte=6)),
                name="account_profile_year_level_valid",
            ),
        ]

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"

    @classmethod
    def generate_reference(cls):
        year = timezone.now().year
        while True:
            ref = f"CCCSP-{year}-{get_random_string(6, REFERENCE_CHARS)}"
            if not cls.objects.filter(reference_number=ref).exists():
                return ref

    def save(self, *args, **kwargs):
        if self.school_id:
            self.school_name = self.school.school_name
        if self.reference_number == "":
            self.reference_number = None
        super().save(*args, **kwargs)
