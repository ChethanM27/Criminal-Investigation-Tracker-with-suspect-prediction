"""
Basic regression/smoke tests for the prediction engine and API.

Run with: python manage.py test predictions
"""
from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status

from cases.models import Case
from suspects.models import Suspect
from predictions import ml_utils, wizard


class ModelSanityTests(TestCase):
    """Checks the trained model behaves like a valid probability model."""

    def setUp(self):
        # Minimal fixture data so tests don't depend on the full synthetic dataset
        self.suspect = Suspect.objects.create(
            suspect_code="SUS-TEST1", first_name="Test", last_name="Suspect",
            age=30, gender="M", known_area="Testville",
            primary_crime_type="THEFT", preferred_location_type="STREET",
            preferred_time_of_day="EVENING", typical_weapon="NONE",
        )

    def test_model_file_exists_or_raises_clear_error(self):
        """If no model is trained, the system should fail with a clear, actionable error."""
        try:
            clf, encoder = ml_utils._load_model()
            self.assertIsNotNone(clf)
            self.assertIsNotNone(encoder)
        except FileNotFoundError as e:
            self.assertIn("train_prediction_model", str(e))

    def test_narrow_suspects_returns_valid_scores(self):
        """Every returned score should be a valid percentage (0-100)."""
        results = wizard.narrow_suspects({"gender": "M"}, top_n=5)
        for r in results:
            self.assertGreaterEqual(r["score"], 0)
            self.assertLessEqual(r["score"], 100)

    def test_narrow_suspects_empty_answers_returns_empty(self):
        results = wizard.narrow_suspects({}, top_n=5)
        self.assertEqual(results, [])

    def test_clue_match_scoring_is_deterministic(self):
        """Same suspect + same answers should always produce the same match score."""
        answers = {"gender": "M", "height_range": "AVERAGE"}
        score1, matched1, hits1, total1 = wizard._rule_match(self.suspect, answers)
        score2, matched2, hits2, total2 = wizard._rule_match(self.suspect, answers)
        self.assertEqual(score1, score2)
        self.assertEqual(matched1, matched2)

    def test_rule_match_weighs_all_answered_fields_equally(self):
        """The core fix this test guards: no single field (e.g. area) should
        be able to dominate the score just by being answered. Each answered,
        rule-matchable field must contribute the same 1/N share."""
        answers = {
            "gender": self.suspect.gender,          # matches
            "build": self.suspect.build,             # matches
            "hair_color": "OTHER" if self.suspect.hair_color != "OTHER" else "BLACK",  # deliberately wrong
            "vehicle_type": "TRUCK" if self.suspect.vehicle_type != "TRUCK" else "VAN",  # deliberately wrong
        }
        score, matched, hits, total = wizard._rule_match(self.suspect, answers)
        self.assertAlmostEqual(score, 0.5)  # exactly 2/4, not skewed toward any one field
        self.assertEqual(hits, 2)
        self.assertEqual(total, 4)
        self.assertEqual(len(matched), 2)


class WizardAPITests(TestCase):
    """End-to-end API tests using Django REST Framework's test client."""

    def setUp(self):
        from accountability.models import OfficerProfile

        self.user = User.objects.create_user(username="testofficer", password="testpass123")
        OfficerProfile.objects.filter(user=self.user).update(role="SUPERVISOR")
        self.client = APIClient()
        resp = self.client.post("/api/auth/token/", {"username": "testofficer", "password": "testpass123"}, format="json")
        self.token = resp.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")

        self.junior_user = User.objects.create_user(username="juniorofficer", password="testpass123")
        # junior_user keeps the default OFFICER role from the post_save signal

        self.suspect = Suspect.objects.create(
            suspect_code="SUS-TEST2", first_name="Jane", last_name="Doe",
            age=28, gender="F", known_area="Testville",
            primary_crime_type="BURGLARY", preferred_location_type="RESIDENTIAL",
            preferred_time_of_day="NIGHT", typical_weapon="NONE",
        )
        self.case = Case.objects.create(
            case_number="CASE-TEST-0001", title="Test case", crime_type="BURGLARY",
            location_type="RESIDENTIAL", area="Testville", time_of_day="NIGHT",
            day_of_week="MON", weapon_used="NONE",
            date_reported="2026-01-01", date_occurred="2026-01-01", status="OPEN",
        )

    def test_unauthenticated_request_rejected(self):
        anon_client = APIClient()
        resp = anon_client.get("/api/cases/")
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_wizard_questions_endpoint(self):
        resp = self.client.get("/api/wizard/questions/")
        self.assertEqual(resp.status_code, 200)
        self.assertGreater(len(resp.data["questions"]), 0)

    def test_wizard_narrow_endpoint(self):
        resp = self.client.post("/api/wizard/narrow/", {
            "answers": {"gender": "F", "crime_type": "BURGLARY"},
            "case_id": self.case.id,
        }, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("results", resp.data)

    def test_wizard_confirm_requires_justification(self):
        """Confirming without a justification must be rejected - no one-click
        accusations."""
        resp = self.client.post("/api/wizard/confirm/", {
            "case_id": self.case.id, "suspect_id": self.suspect.id, "answers": {},
        }, format="json")
        self.assertEqual(resp.status_code, 400)

    def test_wizard_confirm_requires_supervisor_role(self):
        """A regular officer (not supervisor/admin) must not be able to
        finalize a suspect confirmation."""
        junior_client = APIClient()
        resp = junior_client.post("/api/auth/token/", {"username": "juniorofficer", "password": "testpass123"}, format="json")
        junior_client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['access']}")

        resp = junior_client.post("/api/wizard/confirm/", {
            "case_id": self.case.id, "suspect_id": self.suspect.id,
            "justification": "This suspect matches the physical description and known MO.",
            "answers": {},
        }, format="json")
        self.assertEqual(resp.status_code, 403)
        self.case.refresh_from_db()
        self.assertEqual(self.case.status, "OPEN")  # unchanged

    def test_wizard_confirm_closes_case_and_logs_audit_trail(self):
        from accountability.models import AuditLog, SuspectConfirmation

        resp = self.client.post("/api/wizard/confirm/", {
            "case_id": self.case.id, "suspect_id": self.suspect.id,
            "justification": "This suspect matches the physical description and known MO.",
            "answers": {},
        }, format="json")
        self.assertEqual(resp.status_code, 200)

        self.case.refresh_from_db()
        self.assertEqual(self.case.status, "CLOSED")
        self.assertEqual(self.case.confirmed_suspect_id, self.suspect.id)

        # Accountability record must exist and be attributable to a specific person
        confirmation = SuspectConfirmation.objects.get(case=self.case)
        self.assertEqual(confirmation.confirmed_by, self.user)
        self.assertIn("matches", confirmation.justification)

        # Audit trail must record both the confirmation and the status change
        actions = set(AuditLog.objects.filter(target_type="Case", target_id=self.case.id).values_list("action", flat=True))
        self.assertIn("SUSPECT_CONFIRMED", actions)
        self.assertIn("CASE_STATUS_CHANGED", actions)

    def test_case_list_endpoint(self):
        resp = self.client.get("/api/cases/")
        self.assertEqual(resp.status_code, 200)

    def test_suspect_list_endpoint(self):
        resp = self.client.get("/api/suspects/")
        self.assertEqual(resp.status_code, 200)

    def test_dashboard_stats_endpoint(self):
        resp = self.client.get("/api/dashboard/stats/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("total_cases", resp.data)

    def test_me_endpoint_reports_role(self):
        resp = self.client.get("/api/me/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["role"], "SUPERVISOR")

    def test_login_is_audited(self):
        from accountability.models import AuditLog
        count_before = AuditLog.objects.filter(action="LOGIN", actor=self.user).count()
        self.client.post("/api/auth/token/", {"username": "testofficer", "password": "testpass123"}, format="json")
        count_after = AuditLog.objects.filter(action="LOGIN", actor=self.user).count()
        self.assertEqual(count_after, count_before + 1)
