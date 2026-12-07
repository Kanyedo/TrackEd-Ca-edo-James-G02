from django import forms

from accounts.models import AccountProfile, School
from allowances.models import AcademicTerm

from .models import EligibilityRule, FAQ


class EligibilityQuestionnaireForm(forms.Form):
    """F-06 / BR-21: All four answers are required before an advisory result is produced."""

    RESIDENCY_CHOICES = [
        ("", "Select residency status"),
        ("cebu_city", "Cebu City resident / registered voter"),
        ("outside_cebu", "Outside Cebu City"),
    ]
    SCHOOL_HISTORY_CHOICES = [
        ("", "Select senior high school background"),
        ("public_cebu", "Graduated from a public high school in Cebu City"),
        ("private_cebu", "Graduated from a private high school in Cebu City"),
        ("outside_cebu", "Graduated outside Cebu City"),
    ]
    EXISTING_SCHOLARSHIP_CHOICES = [
        ("", "Select existing scholarship status"),
        ("none", "No other government or full scholarship"),
        ("has_other", "Currently receiving another government or full scholarship"),
    ]

    residency = forms.ChoiceField(
        choices=RESIDENCY_CHOICES,
        label="Cebu City residency",
        error_messages={"required": "Select your residency status."},
    )
    school_history = forms.ChoiceField(
        choices=SCHOOL_HISTORY_CHOICES,
        label="High school graduation background",
        error_messages={"required": "Select your high school background."},
    )
    income_bracket = forms.DecimalField(
        min_value=0,
        max_digits=12,
        decimal_places=2,
        label="Annual household income (PHP)",
        help_text="Enter your estimated total annual household income in Philippine Pesos.",
        error_messages={"required": "Enter your estimated annual household income."},
        widget=forms.NumberInput(attrs={"step": "1000", "min": "0", "placeholder": "e.g. 240000"}),
    )
    existing_scholarships = forms.ChoiceField(
        choices=EXISTING_SCHOLARSHIP_CHOICES,
        label="Existing scholarships",
        error_messages={"required": "Indicate whether you hold another scholarship."},
    )


class SchoolForm(forms.ModelForm):
    class Meta:
        model = School
        fields = ("school_name", "contact_person", "is_active")
        labels = {
            "school_name": "Official school name",
            "contact_person": "School representative / contact",
            "is_active": "Active CCCSP partner",
        }

    def clean_school_name(self):
        return self.cleaned_data["school_name"].strip()


class AcademicTermForm(forms.ModelForm):
    class Meta:
        model = AcademicTerm
        fields = ("school_year", "semester", "start_date", "end_date")
        labels = {"school_year": "School year (e.g. 2025-2026)"}
        widgets = {
            "school_year": forms.TextInput(attrs={"placeholder": "2025-2026"}),
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
        }

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get("start_date")
        end = cleaned.get("end_date")
        if start and end and end < start:
            self.add_error("end_date", "End date must be on or after the start date.")
        return cleaned


class EligibilityRuleForm(forms.ModelForm):
    class Meta:
        model = EligibilityRule
        fields = (
            "rule_code",
            "criterion",
            "operator",
            "threshold_value",
            "failure_reason",
            "is_active",
        )
        help_texts = {
            "rule_code": "Unique key, e.g. RES_CEBU or INCOME_CAP.",
            "threshold_value": "Expected value (e.g. cebu_city, public_cebu, none, or 300000).",
        }
        widgets = {"failure_reason": forms.Textarea(attrs={"rows": 3})}

    def clean_rule_code(self):
        return self.cleaned_data["rule_code"].strip().upper()


class FAQForm(forms.ModelForm):
    class Meta:
        model = FAQ
        fields = ("question", "answer", "is_published")
        widgets = {
            "question": forms.Textarea(attrs={"rows": 2}),
            "answer": forms.Textarea(attrs={"rows": 5}),
        }


class UserRoleForm(forms.Form):
    role = forms.ChoiceField(choices=AccountProfile.Role.choices)
    is_active = forms.BooleanField(required=False)
