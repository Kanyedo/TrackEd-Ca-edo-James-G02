from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.db import models


class EligibilityRule(models.Model):
    """SDD Table 8 (ELIGIBILITY_RULE): Configurable rule-base for pre-checker evaluations."""

    class Criterion(models.TextChoices):
        RESIDENCY = "residency", "Residency"
        SCHOOL_HISTORY = "school_history", "School history"
        INCOME_BRACKET = "income_bracket", "Annual household income (PHP)"
        EXISTING_SCHOLARSHIPS = "existing_scholarships", "Existing scholarships"

    class Operator(models.TextChoices):
        EQUALS = "EQUALS", "Equals"
        NOT_EQUALS = "NOT_EQUALS", "Not equals"
        LESS_THAN = "LESS_THAN", "Less than"
        GREATER_THAN = "GREATER_THAN", "Greater than"

    rule_code = models.CharField(max_length=50, unique=True)
    criterion = models.CharField(max_length=100, choices=Criterion.choices)
    operator = models.CharField(max_length=12, choices=Operator.choices)
    threshold_value = models.CharField(max_length=100)
    failure_reason = models.TextField()
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["rule_code"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    operator__in=["EQUALS", "NOT_EQUALS", "LESS_THAN", "GREATER_THAN"]
                ),
                name="eligibility_rule_operator_valid",
            ),
        ]

    def __str__(self):
        return f"{self.rule_code} ({self.get_criterion_display()})"

    def evaluate(self, raw_answer):
        """Evaluate a user answer against this rule's operator and threshold."""
        answer = str(raw_answer).strip()
        threshold = str(self.threshold_value).strip()
        if self.operator == self.Operator.EQUALS:
            return answer.lower() == threshold.lower()
        if self.operator == self.Operator.NOT_EQUALS:
            return answer.lower() != threshold.lower()
        try:
            a_num = Decimal(answer)
            t_num = Decimal(threshold)
        except InvalidOperation:
            return False
        if self.operator == self.Operator.LESS_THAN:
            return a_num < t_num
        if self.operator == self.Operator.GREATER_THAN:
            return a_num > t_num
        return False


class EligibilityCheck(models.Model):
    """SDD Table 9 (ELIGIBILITY_CHECK): Historical executions of the pre-checker."""

    class Result(models.TextChoices):
        LIKELY_ELIGIBLE = "LIKELY_ELIGIBLE", "Likely eligible"
        LIKELY_NOT_ELIGIBLE = "LIKELY_NOT_ELIGIBLE", "Likely not eligible"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="eligibility_checks",
    )
    result = models.CharField(max_length=30, choices=Result.choices)
    checked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-checked_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(result__in=["LIKELY_ELIGIBLE", "LIKELY_NOT_ELIGIBLE"]),
                name="eligibility_check_result_valid",
            ),
        ]

    def __str__(self):
        return f"Check #{self.pk} ({self.get_result_display()})"


class CheckResultDetail(models.Model):
    """SDD Table 10 (CHECK_RESULT_DETAIL): Itemized per-rule result for a check."""

    check_record = models.ForeignKey(
        EligibilityCheck,
        on_delete=models.CASCADE,
        related_name="details",
        db_column="check_id",
    )
    # BR-24: PROTECT ensures rules used in past checks cannot be deleted, only deactivated.
    rule = models.ForeignKey(
        EligibilityRule,
        on_delete=models.PROTECT,
        related_name="check_details",
    )
    answer_value = models.CharField(max_length=255)
    passed = models.BooleanField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["check_record", "rule"],
                name="unique_check_result_detail_per_rule",
            ),
        ]

    def __str__(self):
        return f"Check #{self.check_record_id} · {self.rule.rule_code} ({'pass' if self.passed else 'fail'})"


class FAQ(models.Model):
    """SDD Table 12 (FAQ): Centralized knowledge base for CCCSP guidelines and FAQs."""

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="updated_faqs",
    )
    question = models.TextField()
    answer = models.TextField()
    is_published = models.BooleanField(default=False)

    class Meta:
        ordering = ["-is_published", "id"]
        verbose_name = "FAQ"
        verbose_name_plural = "FAQs"

    def __str__(self):
        return self.question[:80]
