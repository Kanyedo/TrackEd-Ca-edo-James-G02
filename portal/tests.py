from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.db.models import ProtectedError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import AccountProfile, School
from allowances.models import AcademicTerm, AllowanceRecord, BillingSubmission, Notification
from portal.models import CheckResultDetail, EligibilityCheck, EligibilityRule, FAQ

User = get_user_model()


class SDDModulesTestCase(TestCase):
    def setUp(self):
        self.school = School.objects.create(school_name="Cebu Tech", is_active=True)
        self.term = AcademicTerm.objects.create(
            school_year="2025-2026",
            semester=AcademicTerm.Semester.FIRST,
            start_date=date(2025, 8, 1),
            end_date=date(2025, 12, 20),
        )
        self.student = User.objects.create_user(
            username="student1",
            email="student1@example.com",
            password="Password123!",
            first_name="Ana",
            last_name="Reyes",
        )
        profile = self.student.account_profile
        profile.school = self.school
        profile.course = "BSIT"
        profile.year_level = 3
        profile.reference_number = "CCCSP-2026-STU001"
        profile.save()

        self.staff = User.objects.create_user(
            username="staff1",
            email="staff1@example.com",
            password="Password123!",
        )
        self.staff.account_profile.role = AccountProfile.Role.STAFF
        self.staff.account_profile.save()

        self.admin = User.objects.create_user(
            username="admin1",
            email="admin1@example.com",
            password="Password123!",
        )
        self.admin.account_profile.role = AccountProfile.Role.ADMIN
        self.admin.account_profile.save()

    def test_billing_gate_queue_position_and_notifications(self):
        """BR-12, BR-13, BR-14, BR-15, BR-16."""
        self.client.force_login(self.staff)
        claim = AllowanceRecord.objects.create(
            scholar=self.student, term=self.term, created_by=self.staff
        )

        # BR-13: cannot move to for_release without submitted school billing
        resp = self.client.post(
            reverse("allowances:update", args=[claim.pk]),
            {"amount": "10000.00", "status": "for_release", "remarks": ""},
        )
        self.assertEqual(resp.status_code, 200)
        claim.refresh_from_db()
        self.assertEqual(claim.status, AllowanceRecord.Status.AWAITING_BILLING)

        # BR-14: IN_QUEUE requires positive queue_position
        resp = self.client.post(
            reverse("allowances:update", args=[claim.pk]),
            {"amount": "10000.00", "status": "in_queue", "queue_position": "1", "remarks": "Queued"},
        )
        self.assertRedirects(resp, reverse("allowances:detail", args=[claim.pk]))
        claim.refresh_from_db()
        self.assertEqual(claim.status, AllowanceRecord.Status.IN_QUEUE)
        self.assertEqual(claim.queue_position, 1)
        # BR-15 & BR-16: status log has old/new status and creates notification
        self.assertEqual(claim.status_updates.first().old_status, "awaiting_billing")
        self.assertEqual(claim.status_updates.first().new_status, "in_queue")
        self.assertEqual(Notification.objects.filter(user=self.student, claim=claim).count(), 1)

        # Submit school billing, then FOR_RELEASE succeeds and clears queue_position
        BillingSubmission.objects.create(
            school=self.school,
            term=self.term,
            updated_by=self.staff,
            status=BillingSubmission.Status.SUBMITTED,
            due_date=timezone.localdate() - timedelta(days=5),
            submitted_date=timezone.localdate(),
        )
        resp = self.client.post(
            reverse("allowances:update", args=[claim.pk]),
            {"amount": "10000.00", "status": "for_release", "remarks": "Billing verified"},
        )
        self.assertRedirects(resp, reverse("allowances:detail", args=[claim.pk]))
        claim.refresh_from_db()
        self.assertEqual(claim.status, AllowanceRecord.Status.FOR_RELEASE)
        self.assertIsNone(claim.queue_position)

    def test_billing_days_late_and_descending_sort(self):
        """BR-19 & BR-20."""
        school2 = School.objects.create(school_name="Older Overdue School", is_active=True)
        today = timezone.localdate()
        sub_recent = BillingSubmission.objects.create(
            school=self.school,
            term=self.term,
            updated_by=self.staff,
            status=BillingSubmission.Status.PENDING,
            due_date=today - timedelta(days=2),
        )
        sub_older = BillingSubmission.objects.create(
            school=school2,
            term=self.term,
            updated_by=self.staff,
            status=BillingSubmission.Status.PENDING,
            due_date=today - timedelta(days=10),
        )
        self.assertEqual(sub_older.days_late, 10)
        self.assertEqual(sub_recent.days_late, 2)

        self.client.force_login(self.staff)
        resp = self.client.get(reverse("allowances:billing_dashboard"))
        ordered = resp.context["submissions"]
        self.assertEqual([s.pk for s in ordered], [sub_older.pk, sub_recent.pk])

    def test_eligibility_pre_checker_and_non_deletable_rule(self):
        """BR-21, BR-22, BR-23, BR-24, BR-25."""
        rule = EligibilityRule.objects.create(
            rule_code="RES_CEBU",
            criterion=EligibilityRule.Criterion.RESIDENCY,
            operator=EligibilityRule.Operator.EQUALS,
            threshold_value="cebu_city",
            failure_reason="Must be a Cebu City resident.",
            is_active=True,
        )
        resp = self.client.post(
            reverse("portal:eligibility"),
            {
                "residency": "outside_cebu",
                "school_history": "public_cebu",
                "income_bracket": "150000",
                "existing_scholarships": "none",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(EligibilityCheck.objects.count(), 1)
        check = EligibilityCheck.objects.first()
        self.assertEqual(check.result, EligibilityCheck.Result.LIKELY_NOT_ELIGIBLE)
        self.assertContains(resp, "Must be a Cebu City resident.")
        self.assertEqual(CheckResultDetail.objects.filter(check_record=check, passed=False).count(), 1)

        # BR-24: rule used in a past check cannot be deleted
        with self.assertRaises(ProtectedError):
            rule.delete()

    def test_faq_published_only_and_admin_access_control(self):
        """BR-06 & BR-26."""
        FAQ.objects.create(
            updated_by=self.admin, question="Published Q?", answer="Visible.", is_published=True
        )
        FAQ.objects.create(
            updated_by=self.admin, question="Draft Q?", answer="Hidden.", is_published=False
        )
        resp = self.client.get(reverse("portal:faq"))
        self.assertContains(resp, "Published Q?")
        self.assertNotContains(resp, "Draft Q?")

        # Staff cannot access admin master-data management (BR-06)
        self.client.force_login(self.staff)
        resp = self.client.get(reverse("portal:manage_home"))
        self.assertEqual(resp.status_code, 302)

        self.client.force_login(self.admin)
        resp = self.client.get(reverse("portal:manage_home"))
        self.assertEqual(resp.status_code, 200)
