from django.contrib.auth.models import User
from django.db import models


class OfficerProfile(models.Model):
    """Extends the built-in User with the fields real deployment needs: a role
    that drives permissions, and a badge number for accountability records."""

    ROLE_CHOICES = [
        ("OFFICER", "Officer"),
        ("SUPERVISOR", "Supervisor"),
        ("ADMIN", "Administrator"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="officer_profile")
    badge_number = models.CharField(max_length=20, blank=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="OFFICER")
    department = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f"{self.user.username} ({self.role})"

    @property
    def can_confirm_suspects(self):
        return self.role in ("SUPERVISOR", "ADMIN")


class AuditLog(models.Model):
    """Immutable, append-only record of sensitive actions. This is the backbone
    of accountability for any real law-enforcement software: every login,
    every prediction run, every suspect confirmation is attributable to a
    specific person at a specific time. Records are never edited or deleted
    through the application layer - only created."""

    ACTION_CHOICES = [
        ("LOGIN", "Login"),
        ("CASE_CREATED", "Case created"),
        ("CASE_STATUS_CHANGED", "Case status changed"),
        ("PREDICTION_RUN", "Prediction run"),
        ("SUSPECT_CONFIRMED", "Suspect confirmed"),
        ("SUSPECT_VIEWED", "Suspect record viewed"),
    ]

    actor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="audit_entries")
    action = models.CharField(max_length=30, choices=ACTION_CHOICES)
    target_type = models.CharField(max_length=50, blank=True, help_text="e.g. 'Case', 'Suspect'")
    target_id = models.PositiveIntegerField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True, help_text="Action-specific details, e.g. clues used")
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["target_type", "target_id"]),
            models.Index(fields=["actor", "action"]),
        ]

    def __str__(self):
        who = self.actor.username if self.actor else "unknown"
        return f"{who} · {self.action} · {self.created_at:%Y-%m-%d %H:%M}"


class SuspectConfirmation(models.Model):
    """The full accountability record for the single most consequential action
    in the system: attributing a suspect to a case. Deliberately separate from
    Case.confirmed_suspect (a simple pointer) - this is the audit-grade record
    of WHO made the call, WHY (mandatory justification), and WHAT evidence the
    wizard was showing them at the time."""

    case = models.ForeignKey("cases.Case", on_delete=models.CASCADE, related_name="confirmations")
    suspect = models.ForeignKey("suspects.Suspect", on_delete=models.CASCADE)
    confirmed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    justification = models.TextField(help_text="Required: the officer's stated reasoning")
    wizard_answers_snapshot = models.JSONField(default=dict, blank=True)
    confidence_score_at_confirmation = models.FloatField(null=True, blank=True)
    confirmed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-confirmed_at"]

    def __str__(self):
        return f"{self.case.case_number} -> {self.suspect.suspect_code} by {self.confirmed_by}"
