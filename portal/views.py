from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from accounts.models import AccountProfile, School
from accounts.views import admin_required
from allowances.models import AcademicTerm

from .forms import (
    AcademicTermForm,
    EligibilityQuestionnaireForm,
    EligibilityRuleForm,
    FAQForm,
    SchoolForm,
    UserRoleForm,
)
from .models import CheckResultDetail, EligibilityCheck, EligibilityRule, FAQ

User = get_user_model()


# ---- Eligibility Pre-Checker (F-06, F-07, BR-21..BR-25) ----


@require_http_methods(["GET", "POST"])
def eligibility_checker(request):
    form = EligibilityQuestionnaireForm(request.POST if request.method == "POST" else None)
    active_rules = list(EligibilityRule.objects.filter(is_active=True))
    check_result = None
    details = []
    failed_details = []

    if request.method == "POST":
        if not active_rules:
            messages.error(
                request,
                "Eligibility rules have not been configured yet. Please check back later.",
            )
        elif form.is_valid():
            answers = {
                EligibilityRule.Criterion.RESIDENCY: form.cleaned_data["residency"],
                EligibilityRule.Criterion.SCHOOL_HISTORY: form.cleaned_data["school_history"],
                EligibilityRule.Criterion.INCOME_BRACKET: str(
                    form.cleaned_data["income_bracket"]
                ),
                EligibilityRule.Criterion.EXISTING_SCHOLARSHIPS: form.cleaned_data[
                    "existing_scholarships"
                ],
            }
            evaluated = []
            for rule in active_rules:
                ans = answers.get(rule.criterion, "")
                evaluated.append((rule, ans, rule.evaluate(ans)))

            all_passed = all(passed for _, _, passed in evaluated)
            outcome = (
                EligibilityCheck.Result.LIKELY_ELIGIBLE
                if all_passed
                else EligibilityCheck.Result.LIKELY_NOT_ELIGIBLE
            )
            with transaction.atomic():
                check_result = EligibilityCheck.objects.create(
                    user=request.user if request.user.is_authenticated else None,
                    result=outcome,
                )
                details = [
                    CheckResultDetail.objects.create(
                        check_record=check_result,
                        rule=rule,
                        answer_value=ans,
                        passed=passed,
                    )
                    for rule, ans, passed in evaluated
                ]
            failed_details = [d for d in details if not d.passed]
        else:
            messages.error(request, "Please answer all four questions to see your result.")

    recent_checks = (
        EligibilityCheck.objects.filter(user=request.user)[:5]
        if request.user.is_authenticated
        else []
    )
    return render(
        request,
        "portal/eligibility.html",
        {
            "form": form,
            "has_rules": bool(active_rules),
            "check_result": check_result,
            "details": details,
            "failed_details": failed_details,
            "recent_checks": recent_checks,
        },
    )


# ---- FAQ / Requirements Guide (F-11, BR-26) ----


@require_GET
def faq_list(request):
    query = request.GET.get("q", "").strip()
    faqs = FAQ.objects.filter(is_published=True)
    if query:
        faqs = faqs.filter(Q(question__icontains=query) | Q(answer__icontains=query))
    return render(request, "portal/faq.html", {"faqs": faqs, "q": query})


# ---- System Administrator Master Data Management (BR-02, BR-06, BR-24, BR-26) ----


@admin_required
@require_GET
def manage_home(request):
    return render(
        request,
        "portal/manage_home.html",
        {
            "school_count": School.objects.count(),
            "active_school_count": School.objects.filter(is_active=True).count(),
            "term_count": AcademicTerm.objects.count(),
            "rule_count": EligibilityRule.objects.filter(is_active=True).count(),
            "faq_count": FAQ.objects.filter(is_published=True).count(),
            "user_count": User.objects.count(),
        },
    )


@admin_required
@require_GET
def manage_schools(request):
    return render(
        request, "portal/manage_schools.html", {"schools": School.objects.all()}
    )


@admin_required
@require_http_methods(["GET", "POST"])
def manage_school_form(request, pk=None):
    instance = get_object_or_404(School, pk=pk) if pk else None
    form = SchoolForm(request.POST if request.method == "POST" else None, instance=instance)
    if request.method == "POST" and form.is_valid():
        school = form.save()
        messages.success(request, f"Partner school '{school.school_name}' saved.")
        return redirect("portal:manage_schools")
    return render(
        request,
        "portal/manage_form.html",
        {
            "form": form,
            "title": "Edit partner school" if instance else "Add partner school",
            "back_url": "portal:manage_schools",
        },
    )


@admin_required
@require_GET
def manage_terms(request):
    return render(
        request, "portal/manage_terms.html", {"terms": AcademicTerm.objects.all()}
    )


@admin_required
@require_http_methods(["GET", "POST"])
def manage_term_form(request, pk=None):
    instance = get_object_or_404(AcademicTerm, pk=pk) if pk else None
    form = AcademicTermForm(
        request.POST if request.method == "POST" else None, instance=instance
    )
    if request.method == "POST" and form.is_valid():
        term = form.save()
        messages.success(request, f"Academic term '{term}' saved.")
        return redirect("portal:manage_terms")
    return render(
        request,
        "portal/manage_form.html",
        {
            "form": form,
            "title": "Edit academic term" if instance else "Add academic term",
            "back_url": "portal:manage_terms",
        },
    )


@admin_required
@require_GET
def manage_rules(request):
    return render(
        request, "portal/manage_rules.html", {"rules": EligibilityRule.objects.all()}
    )


@admin_required
@require_http_methods(["GET", "POST"])
def manage_rule_form(request, pk=None):
    instance = get_object_or_404(EligibilityRule, pk=pk) if pk else None
    form = EligibilityRuleForm(
        request.POST if request.method == "POST" else None, instance=instance
    )
    if request.method == "POST" and form.is_valid():
        rule = form.save()
        messages.success(request, f"Eligibility rule '{rule.rule_code}' saved.")
        return redirect("portal:manage_rules")
    return render(
        request,
        "portal/manage_form.html",
        {
            "form": form,
            "title": f"Edit rule {instance.rule_code}" if instance else "Add eligibility rule",
            "back_url": "portal:manage_rules",
        },
    )


@admin_required
@require_POST
def manage_rule_toggle(request, pk):
    """BR-24: Deactivate or reactivate a rule without deleting historical evaluations."""
    rule = get_object_or_404(EligibilityRule, pk=pk)
    rule.is_active = not rule.is_active
    rule.save(update_fields=["is_active"])
    state = "activated" if rule.is_active else "deactivated"
    messages.success(request, f"Rule '{rule.rule_code}' {state}.")
    return redirect("portal:manage_rules")


@admin_required
@require_GET
def manage_faqs(request):
    faqs = FAQ.objects.select_related("updated_by").all()
    return render(request, "portal/manage_faqs.html", {"faqs": faqs})


@admin_required
@require_http_methods(["GET", "POST"])
def manage_faq_form(request, pk=None):
    instance = get_object_or_404(FAQ, pk=pk) if pk else None
    form = FAQForm(request.POST if request.method == "POST" else None, instance=instance)
    if request.method == "POST" and form.is_valid():
        faq = form.save(commit=False)
        faq.updated_by = request.user
        faq.save()
        messages.success(request, "FAQ entry saved.")
        return redirect("portal:manage_faqs")
    return render(
        request,
        "portal/manage_form.html",
        {
            "form": form,
            "title": "Edit FAQ entry" if instance else "Add FAQ entry",
            "back_url": "portal:manage_faqs",
        },
    )


@admin_required
@require_POST
def manage_faq_toggle(request, pk):
    faq = get_object_or_404(FAQ, pk=pk)
    faq.is_published = not faq.is_published
    faq.updated_by = request.user
    faq.save(update_fields=["is_published", "updated_by"])
    state = "published" if faq.is_published else "unpublished"
    messages.success(request, f"FAQ entry {state}.")
    return redirect("portal:manage_faqs")


@admin_required
@require_GET
def manage_users(request):
    users = User.objects.select_related("account_profile", "account_profile__school").order_by(
        "username"
    )
    return render(
        request,
        "portal/manage_users.html",
        {"users": users, "roles": AccountProfile.Role.choices},
    )


@admin_required
@require_POST
def manage_user_update(request, pk):
    target = get_object_or_404(User, pk=pk)
    if target.pk == request.user.pk:
        messages.error(request, "You cannot change your own role or deactivate yourself.")
        return redirect("portal:manage_users")
    form = UserRoleForm(request.POST)
    if form.is_valid():
        with transaction.atomic():
            profile, _ = AccountProfile.objects.get_or_create(user=target)
            profile.role = form.cleaned_data["role"]
            profile.save(update_fields=["role"])
            target.is_active = form.cleaned_data["is_active"]
            target.save(update_fields=["is_active"])
        messages.success(request, f"Updated account settings for {target.username}.")
    else:
        messages.error(request, "Invalid account role selection.")
    return redirect("portal:manage_users")
