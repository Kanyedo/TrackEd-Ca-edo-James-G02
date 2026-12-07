import re

from django import forms
from django.contrib.auth import get_user_model

from accounts.models import School

from .models import AcademicTerm, AllowanceRecord, BillingSubmission

User = get_user_model()

REFERENCE_PATTERN = re.compile(r"^[A-Z0-9-]{4,50}$")
REMARKS_MAX_LENGTH = 1000


def student_queryset():
    return User.objects.filter(
        is_active=True,
        is_superuser=False,
        account_profile__role="student",
    ).select_related("account_profile__school")


class ScholarChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, user):
        profile = getattr(user, "account_profile", None)
        school = profile.school.school_name if profile and profile.school else "No school set"
        return f"{user.get_full_name() or user.username} ({school})"


class AllowanceRecordForm(forms.ModelForm):
    scholar = ScholarChoiceField(
        queryset=User.objects.none(),
        empty_label="Select a scholar",
        error_messages={"required": "Choose the scholar this allowance is for."},
    )
    term = forms.ModelChoiceField(
        queryset=AcademicTerm.objects.all(),
        empty_label="Select an academic term",
        error_messages={"required": "Choose an academic term."},
    )

    class Meta:
        model = AllowanceRecord
        fields = ("scholar", "term", "amount", "status", "queue_position", "remarks")
        labels = {
            "term": "Academic term",
            "amount": "Allowance amount (PHP)",
            "queue_position": "Queue position",
            "remarks": "Remarks",
        }
        help_texts = {
            "queue_position": "Required (positive integer) only when status is In queue.",
            "remarks": "Optional note recorded in the status history.",
        }
        widgets = {
            "amount": forms.NumberInput(attrs={"step": "0.01", "min": "1"}),
            "queue_position": forms.NumberInput(attrs={"min": "1", "placeholder": "e.g. 12"}),
            "remarks": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["scholar"].queryset = student_queryset().order_by(
            "first_name", "last_name", "username"
        )
        if self.instance.pk:
            self.fields["scholar"].queryset = User.objects.filter(pk=self.instance.scholar_id)
            self.fields["scholar"].disabled = True
            self.fields["term"].disabled = True
            allowed = self.instance.allowed_next_statuses()
            self.fields["status"].choices = [
                (value, label)
                for value, label in AllowanceRecord.Status.choices
                if value in allowed
            ]
        else:
            del self.fields["status"]
            del self.fields["queue_position"]

    def clean_remarks(self):
        remarks = (self.cleaned_data.get("remarks") or "").strip()
        if len(remarks) > REMARKS_MAX_LENGTH:
            raise forms.ValidationError(
                f"Keep remarks to {REMARKS_MAX_LENGTH} characters or fewer."
            )
        return remarks

    def clean(self):
        cleaned = super().clean()
        if self.instance.pk and self.instance.is_locked:
            raise forms.ValidationError(
                "Released allowances are locked and can no longer be edited."
            )

        status = cleaned.get("status", AllowanceRecord.Status.AWAITING_BILLING)
        queue_position = cleaned.get("queue_position")
        scholar = cleaned.get("scholar") or (self.instance.scholar if self.instance.pk else None)
        term = cleaned.get("term") or (self.instance.term if self.instance.pk else None)

        # BR-14: queue_position is set ONLY while status is IN_QUEUE, positive, unique per term.
        if status == AllowanceRecord.Status.IN_QUEUE:
            if not queue_position or queue_position < 1:
                self.add_error(
                    "queue_position",
                    "Enter a positive queue position when setting status to In queue.",
                )
            elif term:
                dup = AllowanceRecord.objects.filter(
                    term=term, queue_position=queue_position
                )
                if self.instance.pk:
                    dup = dup.exclude(pk=self.instance.pk)
                if dup.exists():
                    self.add_error(
                        "queue_position",
                        f"Queue position #{queue_position} is already taken for {term}.",
                    )
        else:
            cleaned["queue_position"] = None

        # BR-13: cannot move to FOR_RELEASE or RELEASED unless student's school submitted billing.
        if status in (AllowanceRecord.Status.FOR_RELEASE, AllowanceRecord.Status.RELEASED):
            profile = getattr(scholar, "account_profile", None) if scholar else None
            school = profile.school if profile else None
            if not school:
                self.add_error(
                    "status",
                    "Cannot mark For release or Released: this student has no partner school assigned.",
                )
            elif term and not BillingSubmission.objects.filter(
                school=school,
                term=term,
                status=BillingSubmission.Status.SUBMITTED,
            ).exists():
                self.add_error(
                    "status",
                    f"Cannot mark {AllowanceRecord.Status(status).label}: "
                    f"{school.school_name} has not submitted billing for {term}.",
                )

        return cleaned


class BillingSubmissionForm(forms.ModelForm):
    school = forms.ModelChoiceField(
        queryset=School.objects.filter(is_active=True),
        empty_label="Select a partner school",
    )
    term = forms.ModelChoiceField(
        queryset=AcademicTerm.objects.all(),
        empty_label="Select an academic term",
    )

    class Meta:
        model = BillingSubmission
        fields = ("school", "term", "status", "due_date", "submitted_date")
        labels = {
            "school": "Partner school",
            "term": "Academic term",
            "due_date": "Billing due date",
            "submitted_date": "Submission date",
        }
        help_texts = {
            "submitted_date": "Required when status is Submitted. Leave blank while Pending.",
        }
        widgets = {
            "due_date": forms.DateInput(attrs={"type": "date"}),
            "submitted_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["school"].queryset = School.objects.filter(pk=self.instance.school_id)
            self.fields["school"].disabled = True
            self.fields["term"].disabled = True

    def clean(self):
        cleaned = super().clean()
        status = cleaned.get("status")
        submitted_date = cleaned.get("submitted_date")
        if status == BillingSubmission.Status.SUBMITTED and not submitted_date:
            self.add_error(
                "submitted_date",
                "Enter the date billing documents were finalized.",
            )
        if status == BillingSubmission.Status.PENDING:
            cleaned["submitted_date"] = None
        return cleaned


class ReferenceLookupForm(forms.Form):
    reference = forms.CharField(
        max_length=50,
        label="Reference number",
        error_messages={"required": "Enter a reference number."},
        widget=forms.TextInput(
            attrs={"placeholder": "CCCSP-2026-ABC123", "autocomplete": "off"}
        ),
    )

    def clean_reference(self):
        reference = self.cleaned_data["reference"].strip().upper()
        if not REFERENCE_PATTERN.match(reference):
            raise forms.ValidationError(
                "Enter a valid reference number (letters, numbers, and hyphens, e.g. CCCSP-2026-ABC123)."
            )
        return reference
