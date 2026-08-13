from django.db import models


class Suspect(models.Model):
    GENDER_CHOICES = [
        ("M", "Male"),
        ("F", "Female"),
        ("O", "Other"),
    ]

    RISK_LEVEL_CHOICES = [
        ("LOW", "Low"),
        ("MEDIUM", "Medium"),
        ("HIGH", "High"),
    ]

    suspect_code = models.CharField(max_length=20, unique=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    age = models.PositiveIntegerField()
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES)
    address = models.CharField(max_length=255, blank=True)
    known_area = models.CharField(max_length=100, help_text="Area/locality most associated with this suspect")

    primary_crime_type = models.CharField(max_length=50, help_text="Most common crime type committed")
    preferred_location_type = models.CharField(max_length=50, help_text="e.g. Residential, Commercial, Street, Online")
    preferred_time_of_day = models.CharField(max_length=20, help_text="e.g. Morning, Afternoon, Evening, Night")
    typical_weapon = models.CharField(max_length=50, default="None")
    prior_convictions = models.PositiveIntegerField(default=0)
    risk_level = models.CharField(max_length=10, choices=RISK_LEVEL_CHOICES, default="LOW")

    # --- Physical / identifying clue attributes (used by the clue-narrowing wizard) ---
    BUILD_CHOICES = [
        ("SLIM", "Slim"), ("AVERAGE", "Average"), ("ATHLETIC", "Athletic"),
        ("HEAVY", "Heavy"), ("MUSCULAR", "Muscular"),
    ]
    HAIR_COLOR_CHOICES = [
        ("BLACK", "Black"), ("BROWN", "Brown"), ("GREY", "Grey"), ("BALD", "Bald"), ("OTHER", "Other"),
    ]
    VEHICLE_CHOICES = [
        ("NONE", "None"), ("MOTORCYCLE", "Motorcycle"), ("CAR", "Car"),
        ("VAN", "Van"), ("BICYCLE", "Bicycle"), ("TRUCK", "Truck"),
    ]

    height_cm = models.PositiveIntegerField(default=170, help_text="Approximate height in cm")
    build = models.CharField(max_length=20, choices=BUILD_CHOICES, default="AVERAGE")
    hair_color = models.CharField(max_length=20, choices=HAIR_COLOR_CHOICES, default="BLACK")
    has_tattoo_or_scar = models.BooleanField(default=False, help_text="Has a visible tattoo, scar, or other distinguishing mark")
    distinguishing_marks = models.CharField(max_length=200, blank=True, help_text="e.g. 'Scar above left eyebrow', 'Dragon tattoo on forearm'")
    vehicle_type = models.CharField(max_length=20, choices=VEHICLE_CHOICES, default="NONE")

    photo = models.ImageField(upload_to="suspect_photos/", blank=True, null=True)
    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.suspect_code} - {self.first_name} {self.last_name}"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"


class KnownAssociate(models.Model):
    suspect = models.ForeignKey(Suspect, related_name="associates_from", on_delete=models.CASCADE)
    associate = models.ForeignKey(Suspect, related_name="associates_to", on_delete=models.CASCADE)
    relationship = models.CharField(max_length=100, blank=True, help_text="e.g. Accomplice, Family, Gang member")

    class Meta:
        unique_together = ("suspect", "associate")

    def __str__(self):
        return f"{self.suspect} <-> {self.associate}"
