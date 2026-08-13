from rest_framework import serializers
from .models import Suspect, KnownAssociate


class SuspectSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()

    class Meta:
        model = Suspect
        fields = [
            "id", "suspect_code", "first_name", "last_name", "full_name", "age", "gender",
            "address", "known_area", "primary_crime_type", "preferred_location_type",
            "preferred_time_of_day", "typical_weapon", "prior_convictions", "risk_level",
            "height_cm", "build", "hair_color", "has_tattoo_or_scar", "distinguishing_marks",
            "vehicle_type", "photo", "notes", "created_at",
        ]


class SuspectSummarySerializer(serializers.ModelSerializer):
    """Lighter-weight serializer used inside wizard/prediction results."""
    full_name = serializers.ReadOnlyField()

    class Meta:
        model = Suspect
        fields = [
            "id", "suspect_code", "full_name", "known_area", "primary_crime_type",
            "risk_level", "photo",
        ]
