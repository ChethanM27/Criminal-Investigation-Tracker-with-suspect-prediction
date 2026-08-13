import random
from datetime import date, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from faker import Faker

from suspects.models import Suspect
from cases.models import Case

fake = Faker()

CRIME_TYPES = [c[0] for c in Case.CRIME_TYPE_CHOICES]
LOCATION_TYPES = [c[0] for c in Case.LOCATION_TYPE_CHOICES]
TIME_OF_DAY = [c[0] for c in Case.TIME_OF_DAY_CHOICES]
WEAPONS = [c[0] for c in Case.WEAPON_CHOICES]
DAYS = [c[0] for c in Case.DAY_CHOICES]

AREAS = [
    "Banjara Hills", "Jubilee Hills", "Madhapur", "Kukatpally", "Secunderabad",
    "Ameerpet", "Dilsukhnagar", "LB Nagar", "Gachibowli", "Begumpet",
    "Mehdipatnam", "Uppal", "Miyapur", "Kondapur", "Charminar",
]

# A crime-type -> weapon plausibility map so synthetic data is realistic (not pure noise)
WEAPON_BY_CRIME = {
    "THEFT": ["NONE", "NONE", "OTHER"],
    "BURGLARY": ["NONE", "BLUNT_OBJECT", "OTHER"],
    "ASSAULT": ["BLUNT_OBJECT", "KNIFE", "NONE"],
    "ROBBERY": ["KNIFE", "FIREARM", "BLUNT_OBJECT"],
    "FRAUD": ["NONE"],
    "DRUG_OFFENSE": ["NONE", "OTHER"],
    "CYBERCRIME": ["NONE"],
    "HOMICIDE": ["FIREARM", "KNIFE", "BLUNT_OBJECT"],
    "VANDALISM": ["NONE", "OTHER"],
}

LOCATION_BY_CRIME = {
    "THEFT": ["STREET", "COMMERCIAL", "RESIDENTIAL"],
    "BURGLARY": ["RESIDENTIAL", "COMMERCIAL"],
    "ASSAULT": ["STREET", "RESIDENTIAL", "COMMERCIAL"],
    "ROBBERY": ["STREET", "COMMERCIAL"],
    "FRAUD": ["ONLINE", "COMMERCIAL"],
    "DRUG_OFFENSE": ["STREET", "RESIDENTIAL"],
    "CYBERCRIME": ["ONLINE"],
    "HOMICIDE": ["RESIDENTIAL", "STREET"],
    "VANDALISM": ["STREET", "COMMERCIAL"],
}


class Command(BaseCommand):
    help = "Generates synthetic suspects and historical (solved + unsolved) cases for ML training/demo purposes."

    def add_arguments(self, parser):
        parser.add_argument("--suspects", type=int, default=120, help="Number of suspects to generate")
        parser.add_argument("--cases", type=int, default=1800, help="Number of solved cases to generate")
        parser.add_argument("--unsolved", type=int, default=40, help="Number of unsolved/open cases to generate")
        parser.add_argument("--wipe", action="store_true", help="Delete existing suspects/cases first")

    @transaction.atomic
    def handle(self, *args, **options):
        n_suspects = options["suspects"]
        n_cases = options["cases"]
        n_unsolved = options["unsolved"]

        if options["wipe"]:
            self.stdout.write("Wiping existing Case and Suspect data...")
            Case.objects.all().delete()
            Suspect.objects.all().delete()

        self.stdout.write(f"Generating {n_suspects} suspects...")
        suspects = self._generate_suspects(n_suspects)

        self.stdout.write(f"Generating {n_cases} solved (historical) cases...")
        self._generate_cases(suspects, n_cases, solved=True)

        self.stdout.write(f"Generating {n_unsolved} unsolved (open) cases...")
        self._generate_cases(suspects, n_unsolved, solved=False)

        self.stdout.write(self.style.SUCCESS(
            f"Done. {Suspect.objects.count()} suspects, {Case.objects.count()} cases in DB."
        ))

    def _generate_suspects(self, n):
        suspects = []
        existing = Suspect.objects.count()
        for i in range(n):
            code = f"SUS-{existing + i + 1:04d}"
            crime_type = random.choice(CRIME_TYPES)
            gender = random.choice(["M", "F"])
            first = fake.first_name_male() if gender == "M" else fake.first_name_female()

            has_mark = random.random() < 0.35
            mark_descriptions = [
                "Scar above left eyebrow", "Tattoo of a dragon on right forearm",
                "Scar on chin", "Tattoo on neck", "Missing tip of left index finger",
                "Burn scar on left hand", "Tattoo of a skull on upper arm", "Scar across left cheek",
            ]

            s = Suspect(
                suspect_code=code,
                first_name=first,
                last_name=fake.last_name(),
                age=random.randint(18, 55),
                gender=gender,
                address=fake.street_address(),
                known_area=random.choice(AREAS),
                primary_crime_type=crime_type,
                preferred_location_type=random.choice(LOCATION_BY_CRIME[crime_type]),
                preferred_time_of_day=random.choice(TIME_OF_DAY),
                typical_weapon=random.choice(WEAPON_BY_CRIME[crime_type]),
                prior_convictions=random.randint(0, 8),
                risk_level=random.choices(["LOW", "MEDIUM", "HIGH"], weights=[0.5, 0.35, 0.15])[0],
                height_cm=random.randint(152, 195),
                build=random.choice(["SLIM", "AVERAGE", "ATHLETIC", "HEAVY", "MUSCULAR"]),
                hair_color=random.choices(["BLACK", "BROWN", "GREY", "BALD", "OTHER"], weights=[0.45, 0.3, 0.1, 0.1, 0.05])[0],
                has_tattoo_or_scar=has_mark,
                distinguishing_marks=random.choice(mark_descriptions) if has_mark else "",
                vehicle_type=random.choices(
                    ["NONE", "MOTORCYCLE", "CAR", "VAN", "BICYCLE", "TRUCK"],
                    weights=[0.25, 0.3, 0.25, 0.08, 0.08, 0.04]
                )[0],
            )
            suspects.append(s)
        Suspect.objects.bulk_create(suspects)
        return list(Suspect.objects.all())

    def _generate_cases(self, suspects, n, solved=True):
        cases = []
        existing = Case.objects.count()
        for i in range(n):
            case_no = f"CASE-2026-{existing + i + 1:05d}"

            if solved:
                # Pick a suspect and generate a case that mostly matches their MO (with some noise)
                suspect = random.choice(suspects)
                crime_type = suspect.primary_crime_type if random.random() > 0.15 else random.choice(CRIME_TYPES)
                location_type = suspect.preferred_location_type if random.random() > 0.2 else random.choice(LOCATION_BY_CRIME[crime_type])
                time_of_day = suspect.preferred_time_of_day if random.random() > 0.25 else random.choice(TIME_OF_DAY)
                weapon = suspect.typical_weapon if random.random() > 0.2 else random.choice(WEAPON_BY_CRIME[crime_type])
                area = suspect.known_area if random.random() > 0.3 else random.choice(AREAS)
                status = "CLOSED"
                confirmed_suspect = suspect
            else:
                crime_type = random.choice(CRIME_TYPES)
                location_type = random.choice(LOCATION_BY_CRIME[crime_type])
                time_of_day = random.choice(TIME_OF_DAY)
                weapon = random.choice(WEAPON_BY_CRIME[crime_type])
                area = random.choice(AREAS)
                status = random.choice(["OPEN", "UNDER_INVESTIGATION"])
                confirmed_suspect = None

            occurred = date(2024, 1, 1) + timedelta(days=random.randint(0, 900))
            reported = occurred + timedelta(days=random.randint(0, 3))

            c = Case(
                case_number=case_no,
                title=f"{crime_type.replace('_', ' ').title()} incident in {area}",
                description=fake.sentence(nb_words=12),
                crime_type=crime_type,
                location_type=location_type,
                area=area,
                time_of_day=time_of_day,
                day_of_week=random.choice(DAYS),
                weapon_used=weapon,
                date_reported=reported,
                date_occurred=occurred,
                status=status,
                assigned_officer=fake.name(),
                confirmed_suspect=confirmed_suspect,
            )
            cases.append(c)
        Case.objects.bulk_create(cases)
