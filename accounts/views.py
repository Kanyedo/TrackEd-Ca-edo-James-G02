from functools import wraps

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods, require_POST

from allowances.summary import billing_summary, staff_summary, student_summary

from .forms import (
    EmailOrUsernameAuthenticationForm,
    ProfileDetailsForm,
    ProfileUserForm,
    RegistrationForm,
)
from .models import AccountProfile


def user_role(user):
    if not user or not user.is_authenticated:
        return None
    if user.is_superuser:
        return AccountProfile.Role.ADMIN
    profile = AccountProfile.objects.filter(user=user).first()
    return profile.role if profile else AccountProfile.Role.STUDENT


def is_admin_user(user):
    return user_role(user) == AccountProfile.Role.ADMIN


def is_staff_or_admin(user):
    return user_role(user) in (AccountProfile.Role.STAFF, AccountProfile.Role.ADMIN)


def dashboard_url(user):
    if is_staff_or_admin(user):
        return "accounts:staff_dashboard"
    return "accounts:student_dashboard"


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(request, *args, **kwargs):
            if user_role(request.user) not in roles:
                messages.error(request, "You do not have permission to view that page.")
                return redirect(dashboard_url(request.user))
            return view(request, *args, **kwargs)

        return wrapped

    return decorator


def admin_required(view):
    """BR-06: Only admin accounts may manage schools, terms, rules, FAQs, and roles."""
    return role_required(AccountProfile.Role.ADMIN)(view)


def safe_next_url(request):
    """Return the ?next= address only if it points back to this site."""
    target = request.POST.get("next") or request.GET.get("next") or ""
    if target and url_has_allowed_host_and_scheme(
        target,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return target
    return ""


@require_http_methods(["GET", "POST"])
def register(request):
    if request.user.is_authenticated:
        return redirect(dashboard_url(request.user))
    form = RegistrationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your student account has been created. You can now log in.")
        return redirect("accounts:login")
    return render(request, "accounts/register.html", {"form": form})


@require_http_methods(["GET", "POST"])
def login_view(request):
    if request.user.is_authenticated:
        return redirect(dashboard_url(request.user))
    form = EmailOrUsernameAuthenticationForm(
        request,
        data=request.POST if request.method == "POST" else None,
    )
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        login(request, user)
        messages.success(request, "Welcome back.")
        return redirect(safe_next_url(request) or dashboard_url(user))
    if request.method == "POST":
        messages.error(request, "The email/username or password you entered is incorrect.")
    return render(
        request,
        "accounts/login.html",
        {"form": form, "next": safe_next_url(request)},
    )


@login_required
@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect("accounts:login")


@login_required
def dashboard(request):
    return redirect(dashboard_url(request.user))


@role_required(AccountProfile.Role.STUDENT)
def student_dashboard(request):
    profile_record, _ = AccountProfile.objects.select_related("school").get_or_create(
        user=request.user
    )
    return render(
        request,
        "accounts/student_dashboard.html",
        {
            "allowance_summary": student_summary(request.user),
            "profile": profile_record,
        },
    )


@role_required(AccountProfile.Role.STAFF, AccountProfile.Role.ADMIN)
def staff_dashboard(request):
    return render(
        request,
        "accounts/staff_dashboard.html",
        {
            "allowance_summary": staff_summary(),
            "billing_summary": billing_summary(),
            "is_admin": is_admin_user(request.user),
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def profile(request):
    profile_record, _ = AccountProfile.objects.select_related("school").get_or_create(
        user=request.user
    )
    is_student = user_role(request.user) == AccountProfile.Role.STUDENT
    post_data = request.POST if request.method == "POST" else None
    user_form = ProfileUserForm(post_data, instance=request.user, prefix="user")
    details_form = ProfileDetailsForm(
        post_data,
        instance=profile_record,
        prefix="profile",
        is_student=is_student,
    )
    if request.method == "POST":
        if user_form.is_valid() and details_form.is_valid():
            with transaction.atomic():
                user_form.save()
                details_form.save()
            messages.success(request, "Your profile has been updated.")
            return redirect("accounts:profile")
        messages.error(request, "Please correct the errors below.")
    return render(
        request,
        "accounts/profile.html",
        {
            "user_form": user_form,
            "details_form": details_form,
            "profile_record": profile_record,
            "is_student": is_student,
        },
    )
