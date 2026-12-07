from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import AccountProfile, School

User = get_user_model()


class EmailOrUsernameAuthenticationForm(AuthenticationForm):
    """Allow login with either email address (SDD APP_USER) or username."""

    username = forms.CharField(
        label="Email or username",
        widget=forms.TextInput(attrs={"autofocus": True, "autocomplete": "username"}),
    )

    def clean(self):
        identifier = (self.cleaned_data.get("username") or "").strip()
        password = self.cleaned_data.get("password")

        if identifier and password:
            lookup_username = identifier
            if "@" in identifier:
                matched = User.objects.filter(email__iexact=identifier).first()
                if matched:
                    lookup_username = matched.get_username()
            self.user_cache = authenticate(
                self.request, username=lookup_username, password=password
            )
            if self.user_cache is None:
                raise self.get_invalid_login_error()
            self.confirm_login_allowed(self.user_cache)

        return self.cleaned_data


class RegistrationForm(UserCreationForm):
    email = forms.EmailField()
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email")

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("An account with this username already exists.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            profile, _ = AccountProfile.objects.get_or_create(user=user)
            if not profile.reference_number:
                profile.reference_number = AccountProfile.generate_reference()
                profile.save(update_fields=["reference_number"])
        return user


class ProfileUserForm(forms.ModelForm):
    email = forms.EmailField()
    # Required here even though Django's User model allows blank names, so a
    # profile save cannot wipe out the user's name.
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email


class ProfileDetailsForm(forms.ModelForm):
    school = forms.ModelChoiceField(
        queryset=School.objects.filter(is_active=True),
        required=False,
        empty_label="Select your partner school",
    )

    class Meta:
        model = AccountProfile
        fields = ("school", "course", "year_level", "reference_number", "phone_number")
        labels = {
            "school": "Partner school",
            "year_level": "Year level (1–6)",
            "reference_number": "CCCSP reference number",
        }
        help_texts = {
            "phone_number": "Optional. For example 0917 123 4567.",
            "reference_number": "Unique student CCCSP identification code.",
        }
        widgets = {
            "year_level": forms.NumberInput(attrs={"min": 1, "max": 6}),
            "course": forms.TextInput(attrs={"placeholder": "e.g., BS Information Technology"}),
            "reference_number": forms.TextInput(attrs={"placeholder": "CCCSP-2026-ABC123"}),
        }

    def __init__(self, *args, is_student=True, **kwargs):
        super().__init__(*args, **kwargs)
        self.is_student = is_student
        active_schools = School.objects.filter(is_active=True)
        self.fields["school"].queryset = active_schools
        if not is_student:
            for name in ("school", "course", "year_level", "reference_number"):
                self.fields.pop(name, None)
        else:
            # BR-08: require active partner school when schools are configured
            self.fields["school"].required = active_schools.exists()
            self.fields["course"].required = True
            self.fields["year_level"].required = True
            self.fields["reference_number"].required = True

    def clean_phone_number(self):
        return (self.cleaned_data.get("phone_number") or "").strip()

    def clean_course(self):
        return (self.cleaned_data.get("course") or "").strip()

    def clean_reference_number(self):
        ref = (self.cleaned_data.get("reference_number") or "").strip().upper()
        if not ref:
            return None
        qs = AccountProfile.objects.filter(reference_number__iexact=ref)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("This reference number is already assigned to another student.")
        return ref
