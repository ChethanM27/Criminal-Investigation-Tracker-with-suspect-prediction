from django.contrib import admin
from .models import Suspect, KnownAssociate


@admin.register(Suspect)
class SuspectAdmin(admin.ModelAdmin):
    list_display = ("suspect_code", "full_name", "age", "gender", "primary_crime_type", "known_area", "risk_level", "prior_convictions")
    list_filter = ("primary_crime_type", "risk_level", "gender", "preferred_location_type")
    search_fields = ("suspect_code", "first_name", "last_name", "known_area")


@admin.register(KnownAssociate)
class KnownAssociateAdmin(admin.ModelAdmin):
    list_display = ("suspect", "associate", "relationship")
