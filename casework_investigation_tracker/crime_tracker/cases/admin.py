from django.contrib import admin
from .models import Case, Evidence, Witness


class EvidenceInline(admin.TabularInline):
    model = Evidence
    extra = 1


class WitnessInline(admin.TabularInline):
    model = Witness
    extra = 1


@admin.register(Case)
class CaseAdmin(admin.ModelAdmin):
    list_display = ("case_number", "title", "crime_type", "area", "status", "date_reported", "confirmed_suspect")
    list_filter = ("crime_type", "status", "location_type", "time_of_day")
    search_fields = ("case_number", "title", "area")
    inlines = [EvidenceInline, WitnessInline]


@admin.register(Evidence)
class EvidenceAdmin(admin.ModelAdmin):
    list_display = ("case", "evidence_type", "collected_by", "collected_on")


@admin.register(Witness)
class WitnessAdmin(admin.ModelAdmin):
    list_display = ("name", "case", "contact_info")
