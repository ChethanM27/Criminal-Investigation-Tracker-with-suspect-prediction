from django.db import models
from suspects.models import Suspect


class Case(models.Model):
    STATUS_CHOICES = [
        ("OPEN", "Open"),
        ("UNDER_INVESTIGATION", "Under Investigation"),
        ("CLOSED", "Closed"),
        ("COLD", "Cold Case"),
    ]

    CRIME_TYPE_CHOICES = [
        ("THEFT", "Theft"),
        ("BURGLARY", "Burglary"),
        ("ASSAULT", "Assault"),
        ("ROBBERY", "Robbery"),
        ("FRAUD", "Fraud"),
        ("DRUG_OFFENSE", "Drug Offense"),
        ("CYBERCRIME", "Cybercrime"),
        ("HOMICIDE", "Homicide"),
        ("VANDALISM", "Vandalism"),
    ]

    LOCATION_TYPE_CHOICES = [
        ("RESIDENTIAL", "Residential"),
        ("COMMERCIAL", "Commercial"),
        ("STREET", "Street/Public"),
        ("ONLINE", "Online"),
        ("INDUSTRIAL", "Industrial"),
    ]

    TIME_OF_DAY_CHOICES = [
        ("MORNING", "Morning"),
        ("AFTERNOON", "Afternoon"),
        ("EVENING", "Evening"),
        ("NIGHT", "Night"),
    ]

    WEAPON_CHOICES = [
        ("NONE", "None"),
        ("KNIFE", "Knife"),
        ("FIREARM", "Firearm"),
        ("BLUNT_OBJECT", "Blunt Object"),
        ("OTHER", "Other"),
    ]

    DAY_CHOICES = [
        ("MON", "Monday"), ("TUE", "Tuesday"), ("WED", "Wednesday"),
        ("THU", "Thursday"), ("FRI", "Friday"), ("SAT", "Saturday"), ("SUN", "Sunday"),
    ]

    case_number = models.CharField(max_length=20, unique=True)  # e.g. CASE-2026-0001
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)

    crime_type = models.CharField(max_length=30, choices=CRIME_TYPE_CHOICES)
    location_type = models.CharField(max_length=30, choices=LOCATION_TYPE_CHOICES)
    area = models.CharField(max_length=100, help_text="Locality/neighborhood where crime occurred")
    time_of_day = models.CharField(max_length=20, choices=TIME_OF_DAY_CHOICES)
    day_of_week = models.CharField(max_length=3, choices=DAY_CHOICES)
    weapon_used = models.CharField(max_length=30, choices=WEAPON_CHOICES, default="NONE")

    date_reported = models.DateField()
    date_occurred = models.DateField()
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default="OPEN")

    assigned_officer = models.CharField(max_length=100, blank=True)
    confirmed_suspect = models.ForeignKey(
        Suspect, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="confirmed_cases",
        help_text="Set once the case is solved - used as training label for the ML model"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date_reported"]

    def __str__(self):
        return f"{self.case_number} - {self.title}"


class Evidence(models.Model):
    EVIDENCE_TYPE_CHOICES = [
        ("PHYSICAL", "Physical"),
        ("DIGITAL", "Digital"),
        ("WITNESS_STATEMENT", "Witness Statement"),
        ("CCTV", "CCTV Footage"),
        ("FORENSIC", "Forensic"),
        ("OTHER", "Other"),
    ]

    case = models.ForeignKey(Case, related_name="evidence_items", on_delete=models.CASCADE)
    evidence_type = models.CharField(max_length=30, choices=EVIDENCE_TYPE_CHOICES)
    description = models.TextField()
    collected_by = models.CharField(max_length=100, blank=True)
    collected_on = models.DateField(null=True, blank=True)
    file = models.FileField(upload_to="evidence_files/", blank=True, null=True)

    def __str__(self):
        return f"Evidence #{self.id} for {self.case.case_number}"


class Witness(models.Model):
    case = models.ForeignKey(Case, related_name="witnesses", on_delete=models.CASCADE)
    name = models.CharField(max_length=150)
    contact_info = models.CharField(max_length=150, blank=True)
    statement = models.TextField(blank=True)

    def __str__(self):
        return f"{self.name} ({self.case.case_number})"
