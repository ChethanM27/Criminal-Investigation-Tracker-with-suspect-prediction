from rest_framework import serializers
from .models import Case, Evidence, Witness
from suspects.serializers import SuspectSummarySerializer


class EvidenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Evidence
        fields = ["id", "evidence_type", "description", "collected_by", "collected_on", "file"]


class WitnessSerializer(serializers.ModelSerializer):
    class Meta:
        model = Witness
        fields = ["id", "name", "contact_info", "statement"]


class CaseListSerializer(serializers.ModelSerializer):
    confirmed_suspect = SuspectSummarySerializer(read_only=True)

    class Meta:
        model = Case
        fields = [
            "id", "case_number", "title", "crime_type", "location_type", "area",
            "time_of_day", "day_of_week", "weapon_used", "date_reported", "date_occurred",
            "status", "assigned_officer", "confirmed_suspect",
        ]


class CaseDetailSerializer(serializers.ModelSerializer):
    confirmed_suspect = SuspectSummarySerializer(read_only=True)
    evidence_items = EvidenceSerializer(many=True, read_only=True)
    witnesses = WitnessSerializer(many=True, read_only=True)

    class Meta:
        model = Case
        fields = [
            "id", "case_number", "title", "description", "crime_type", "location_type", "area",
            "time_of_day", "day_of_week", "weapon_used", "date_reported", "date_occurred",
            "status", "assigned_officer", "confirmed_suspect", "evidence_items", "witnesses",
        ]


class CaseCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Case
        fields = [
            "case_number", "title", "description", "crime_type", "location_type", "area",
            "time_of_day", "day_of_week", "weapon_used", "date_reported", "date_occurred",
            "status", "assigned_officer",
        ]
