from django.contrib import admin

from .models import CheckResultDetail, EligibilityCheck, EligibilityRule, FAQ


@admin.register(EligibilityRule)
class EligibilityRuleAdmin(admin.ModelAdmin):
    list_display = ("rule_code", "criterion", "operator", "threshold_value", "is_active")
    list_filter = ("criterion", "operator", "is_active")
    search_fields = ("rule_code", "failure_reason")


class CheckResultDetailInline(admin.TabularInline):
    model = CheckResultDetail
    extra = 0
    readonly_fields = ("rule", "answer_value", "passed")
    can_delete = False


@admin.register(EligibilityCheck)
class EligibilityCheckAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "result", "checked_at")
    list_filter = ("result",)
    readonly_fields = ("user", "result", "checked_at")
    inlines = (CheckResultDetailInline,)


@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ("question", "is_published", "updated_by")
    list_filter = ("is_published",)
    search_fields = ("question", "answer")
