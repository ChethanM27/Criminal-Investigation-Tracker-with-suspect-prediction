from rest_framework import serializers
from .models import AuditLog, OfficerProfile, SuspectConfirmation


class OfficerProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = OfficerProfile
        fields = ["username", "badge_number", "role", "department", "can_confirm_suspects"]


class AuditLogSerializer(serializers.ModelSerializer):
    actor_username = serializers.CharField(source="actor.username", read_only=True, default=None)

    class Meta:
        model = AuditLog
        fields = ["id", "actor_username", "action", "target_type", "target_id", "metadata", "created_at"]


class SuspectConfirmationSerializer(serializers.ModelSerializer):
    confirmed_by_username = serializers.CharField(source="confirmed_by.username", read_only=True, default=None)
    suspect_code = serializers.CharField(source="suspect.suspect_code", read_only=True)
    suspect_name = serializers.CharField(source="suspect.full_name", read_only=True)

    class Meta:
        model = SuspectConfirmation
        fields = [
            "id", "confirmed_by_username", "suspect_code", "suspect_name",
            "justification", "confidence_score_at_confirmation", "confirmed_at",
        ]
