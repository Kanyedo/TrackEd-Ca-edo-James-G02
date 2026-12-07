"""Seed default Cebu City pilot data for TrackEd Cebu (idempotent)."""

from datetime import date

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from accounts.models import School
from allowances.models import AcademicTerm
from portal.models import EligibilityRule, FAQ

User = get_user_model()

DEFAULT_SCHOOLS = [
    ("Cebu Technological University - Main Campus", "CTU Scholarship Coordinator"),
    ("Cebu Institute of Technology - University", "CIT-U Student Affairs Office"),
    ("University of Cebu - Main Campus", "UC Scholarship Office"),
    ("University of San Jose - Recoletos", "USJ-R Accounting & Billing"),
    ("University of San Carlos", "USC Financial Aid Office"),
]

DEFAULT_RULES = [
    {
        "rule_code": "RES_CEBU",
        "criterion": EligibilityRule.Criterion.RESIDENCY,
        "operator": EligibilityRule.Operator.EQUALS,
        "threshold_value": "cebu_city",
        "failure_reason": "Applicants must be bona fide Cebu City residents or registered voters.",
    },
    {
        "rule_code": "HS_PUBLIC_CEBU",
        "criterion": EligibilityRule.Criterion.SCHOOL_HISTORY,
        "operator": EligibilityRule.Operator.EQUALS,
        "threshold_value": "public_cebu",
        "failure_reason": "CCCSP prioritizes graduates of public high schools in Cebu City.",
    },
    {
        "rule_code": "INCOME_CAP",
        "criterion": EligibilityRule.Criterion.INCOME_BRACKET,
        "operator": EligibilityRule.Operator.LESS_THAN,
        "threshold_value": "300000",
        "failure_reason": "Annual household income must be below PHP 300,000.00.",
    },
    {
        "rule_code": "NO_OTHER_SCHOLARSHIP",
        "criterion": EligibilityRule.Criterion.EXISTING_SCHOLARSHIPS,
        "operator": EligibilityRule.Operator.EQUALS,
        "threshold_value": "none",
        "failure_reason": "Applicants must not be receiving another full government scholarship.",
    },
]

DEFAULT_FAQS = [
    (
        "Why is my allowance still marked Awaiting billing?",
        "Your partner school must submit its official billing documents to the CCCSP office for the current term before claims can move to For release. You can see your school's billing status directly on your allowance detail page.",
    ),
    (
        "How does the queue position work?",
        "Once your claim enters In queue, CCCSP staff assign a sequential queue number for that academic term. Queue numbers are cleared automatically once your claim moves to For release or Released.",
    ),
    (
        "Does passing the Eligibility Pre-Checker submit my scholarship application?",
        "No. The pre-checker provides a non-binding advisory estimate based on current CCCSP rules. You still need to submit your formal physical application and required documents to the CCCSP office.",
    ),
    (
        "What documents should I prepare for a CCCSP application?",
        "Prepare your Cebu City residency certificate or voter's certification, public high school diploma/Form 138, proof of household income or certificate of indigency, and enrollment assessment from a CCCSP partner school.",
    ),
]


class Command(BaseCommand):
    help = "Seed default partner schools, academic terms, eligibility rules, and FAQs."

    def handle(self, *args, **options):
        for name, contact in DEFAULT_SCHOOLS:
            School.objects.get_or_create(
                school_name=name, defaults={"contact_person": contact, "is_active": True}
            )

        AcademicTerm.objects.get_or_create(
            school_year="2025-2026",
            semester=AcademicTerm.Semester.FIRST,
            defaults={"start_date": date(2025, 8, 1), "end_date": date(2025, 12, 20)},
        )
        AcademicTerm.objects.get_or_create(
            school_year="2025-2026",
            semester=AcademicTerm.Semester.SECOND,
            defaults={"start_date": date(2026, 1, 15), "end_date": date(2026, 5, 31)},
        )

        for rule in DEFAULT_RULES:
            EligibilityRule.objects.get_or_create(
                rule_code=rule["rule_code"],
                defaults={
                    "criterion": rule["criterion"],
                    "operator": rule["operator"],
                    "threshold_value": rule["threshold_value"],
                    "failure_reason": rule["failure_reason"],
                    "is_active": True,
                },
            )

        admin_user = (
            User.objects.filter(is_superuser=True).first()
            or User.objects.filter(account_profile__role="admin").first()
            or User.objects.first()
        )
        if admin_user:
            for question, answer in DEFAULT_FAQS:
                FAQ.objects.get_or_create(
                    question=question,
                    defaults={
                        "answer": answer,
                        "is_published": True,
                        "updated_by": admin_user,
                    },
                )

        self.stdout.write(self.style.SUCCESS("Seeded default SDD pilot data."))
