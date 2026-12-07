"""Seed default Cebu City pilot data for TrackEd Cebu (idempotent)."""

from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import AccountProfile, School
from allowances.models import AcademicTerm, AllowanceRecord, BillingSubmission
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
    help = "Seed default partner schools, academic terms, eligibility rules, FAQs, and optional demo accounts."

    def add_arguments(self, parser):
        parser.add_argument(
            "--demo-accounts",
            action="store_true",
            help="Also create one test account per role (student, staff, admin) and sample billing/claim records.",
        )

    def handle(self, *args, **options):
        schools = []
        for name, contact in DEFAULT_SCHOOLS:
            school, _ = School.objects.get_or_create(
                school_name=name, defaults={"contact_person": contact, "is_active": True}
            )
            schools.append(school)

        term1, _ = AcademicTerm.objects.get_or_create(
            school_year="2025-2026",
            semester=AcademicTerm.Semester.FIRST,
            defaults={"start_date": date(2025, 8, 1), "end_date": date(2025, 12, 20)},
        )
        term2, _ = AcademicTerm.objects.get_or_create(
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

        if options.get("demo_accounts"):
            admin_u, created = User.objects.get_or_create(
                username="admin",
                defaults={
                    "email": "admin@tracked.local",
                    "first_name": "System",
                    "last_name": "Admin",
                    "is_staff": True,
                    "is_superuser": True,
                },
            )
            if created:
                admin_u.set_password("Admin1234!")
                admin_u.save()
            admin_p, _ = AccountProfile.objects.get_or_create(user=admin_u)
            admin_p.role = AccountProfile.Role.ADMIN
            admin_p.save(update_fields=["role"])

            staff_u, created = User.objects.get_or_create(
                username="staff",
                defaults={
                    "email": "staff@tracked.local",
                    "first_name": "CCCSP",
                    "last_name": "Staff",
                },
            )
            if created:
                staff_u.set_password("Staff1234!")
                staff_u.save()
            staff_p, _ = AccountProfile.objects.get_or_create(user=staff_u)
            staff_p.role = AccountProfile.Role.STAFF
            staff_p.save(update_fields=["role"])

            student_u, created = User.objects.get_or_create(
                username="student",
                defaults={
                    "email": "student@tracked.local",
                    "first_name": "Juan",
                    "last_name": "Dela Cruz",
                },
            )
            if created:
                student_u.set_password("Student1234!")
                student_u.save()
            stu_p, _ = AccountProfile.objects.get_or_create(user=student_u)
            stu_p.role = AccountProfile.Role.STUDENT
            stu_p.school = stu_p.school or schools[1]
            stu_p.course = stu_p.course or "BS Information Technology"
            stu_p.year_level = stu_p.year_level or 3
            stu_p.reference_number = stu_p.reference_number or "CCCSP-2026-DEMO01"
            stu_p.save()

            today = timezone.localdate()
            BillingSubmission.objects.get_or_create(
                school=schools[1],
                term=term2,
                defaults={
                    "updated_by": staff_u,
                    "status": BillingSubmission.Status.PENDING,
                    "due_date": today - timedelta(days=12),
                },
            )
            BillingSubmission.objects.get_or_create(
                school=schools[0],
                term=term2,
                defaults={
                    "updated_by": staff_u,
                    "status": BillingSubmission.Status.SUBMITTED,
                    "due_date": today - timedelta(days=5),
                    "submitted_date": today - timedelta(days=2),
                },
            )
            BillingSubmission.objects.get_or_create(
                school=schools[2],
                term=term2,
                defaults={
                    "updated_by": staff_u,
                    "status": BillingSubmission.Status.PENDING,
                    "due_date": today - timedelta(days=21),
                },
            )

            claim, claim_created = AllowanceRecord.objects.get_or_create(
                scholar=student_u,
                term=term2,
                defaults={
                    "created_by": staff_u,
                    "status": AllowanceRecord.Status.IN_QUEUE,
                    "queue_position": 1,
                },
            )
            if claim_created:
                claim.log_status(
                    staff_u,
                    old_status=AllowanceRecord.Status.AWAITING_BILLING,
                    remarks="Queued while awaiting partner school billing submission.",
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
