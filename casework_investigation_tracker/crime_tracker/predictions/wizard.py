"""
Clue-Narrowing Wizard Engine
----------------------------
Powers the step-by-step "Investigate" wizard. As the user answers questions about
a crime, we recompute a ranked suspect list using a HYBRID score with two parts:

  1. RULE-BASED MATCH (the primary driver, ~70% of the score). EVERY answered
     field - crime type, location type, area, time of day, weapon used, AND all
     physical/identifying clues (gender, height, build, hair, tattoo, vehicle,
     age) - is compared directly against the suspect's stored profile and
     contributes EQUALLY to the match score. This is deliberate: early versions
     of this engine let the ML model's internal feature weighting dominate, and
     it turned out to over-weight "area" simply because area has more distinct
     values (15) than e.g. weapon (5) - a cardinality artifact of how tree
     models split one-hot features, not a real signal that location matters
     more than physical description or MO. Equal weighting here means an
     officer who has strong physical-description evidence but weak location
     data still gets a meaningful, honest ranking - not one silently dominated
     by whichever field happens to have the most categories.

  2. ML SCORE (a supporting signal, ~30% of the score) - the trained
     RandomForestClassifier, which can pick up on subtler historical patterns
     (like day-of-week effects or feature *combinations*) that simple 1:1
     rule matching can't see. It supplements the transparent rule score; it
     doesn't override it.

  final_score = W_RULE * rule_component + W_ML * ml_component

Both components are normalized to [0, 1] before combining. Every match -
rule-based or not - is explainable: matched_clues always lists exactly which
answered fields this suspect matched, so a result is never a black-box number.
"""

from suspects.models import Suspect
from cases.models import Case
from . import ml_utils

W_RULE = 0.70
W_ML = 0.30

# ---------------------------------------------------------------------------
# Question schema
# ---------------------------------------------------------------------------

def _choice_options(choices):
    return [{"value": v, "label": l} for v, l in choices]


HEIGHT_BANDS = [
    ("SHORT", "Short (under 165 cm)", (0, 165)),
    ("AVERAGE", "Average (165-180 cm)", (165, 180)),
    ("TALL", "Tall (over 180 cm)", (180, 999)),
]

AGE_BANDS = [
    ("YOUNG", "Under 25", (0, 25)),
    ("ADULT", "25-40", (25, 40)),
    ("MIDDLE", "41-55", (41, 55)),
    ("OLDER", "Over 55", (56, 200)),
]

TATTOO_OPTIONS = [
    {"value": "YES", "label": "Yes, witness/evidence confirms a mark"},
    {"value": "NO", "label": "No mark reported"},
]


def get_questions():
    """Returns the ordered question list the frontend renders. The frontend
    now also lets the officer jump directly to any question and edit a prior
    answer, rather than only stepping forward - so this order is a sensible
    default, not a hard constraint."""
    areas = list(Suspect.objects.values_list("known_area", flat=True).distinct().order_by("known_area"))
    return [
        {"id": "crime_type", "group": "case", "short": "Crime", "text": "What type of crime occurred?",
         "options": _choice_options(Case.CRIME_TYPE_CHOICES)},
        {"id": "location_type", "group": "case", "short": "Location type", "text": "What type of location was it?",
         "options": _choice_options(Case.LOCATION_TYPE_CHOICES)},
        {"id": "area", "group": "case", "short": "Area", "text": "Which area did it happen in?",
         "options": [{"value": a, "label": a} for a in areas]},
        {"id": "time_of_day", "group": "case", "short": "Time", "text": "What time of day did it happen?",
         "options": _choice_options(Case.TIME_OF_DAY_CHOICES)},
        {"id": "day_of_week", "group": "case", "short": "Day", "text": "What day of the week was it?",
         "options": _choice_options(Case.DAY_CHOICES)},
        {"id": "weapon_used", "group": "case", "short": "Weapon", "text": "Was a weapon involved? Which kind?",
         "options": _choice_options(Case.WEAPON_CHOICES)},
        {"id": "gender", "group": "clue", "short": "Gender", "text": "What was the suspect's gender (per witness/CCTV)?",
         "options": _choice_options(Suspect.GENDER_CHOICES)},
        {"id": "age_range", "group": "clue", "short": "Age", "text": "Approximate age of the suspect?",
         "options": [{"value": v, "label": l} for v, l, _ in AGE_BANDS]},
        {"id": "height_range", "group": "clue", "short": "Height", "text": "Approximate height of the suspect?",
         "options": [{"value": v, "label": l} for v, l, _ in HEIGHT_BANDS]},
        {"id": "build", "group": "clue", "short": "Build", "text": "What was the suspect's build?",
         "options": _choice_options(Suspect.BUILD_CHOICES)},
        {"id": "hair_color", "group": "clue", "short": "Hair", "text": "What was the suspect's hair color?",
         "options": _choice_options(Suspect.HAIR_COLOR_CHOICES)},
        {"id": "has_tattoo_or_scar", "group": "clue", "short": "Marks", "text": "Any visible tattoo, scar, or distinguishing mark reported?",
         "options": TATTOO_OPTIONS},
        {"id": "vehicle_type", "group": "clue", "short": "Vehicle", "text": "Was a vehicle seen? What kind?",
         "options": _choice_options(Suspect.VEHICLE_CHOICES)},
    ]


CASE_FIELDS = {"crime_type", "location_type", "area", "time_of_day", "day_of_week", "weapon_used"}
CLUE_FIELDS = {"gender", "age_range", "height_range", "build", "hair_color", "has_tattoo_or_scar", "vehicle_type"}

# Case-context fields that have a direct, rule-matchable analog on the Suspect
# profile. day_of_week deliberately has none (no per-suspect "usual day" field
# exists, nor should it be invented just to force a match) - it's ML-signal only.
CASE_FIELD_TO_SUSPECT_ATTR = {
    "crime_type": ("primary_crime_type", "Crime type matches this suspect's history"),
    "location_type": ("preferred_location_type", "Location type matches this suspect's pattern"),
    "area": ("known_area", "Known to frequent this area"),
    "time_of_day": ("preferred_time_of_day", "Time of day matches this suspect's pattern"),
    "weapon_used": ("typical_weapon", "Weapon matches this suspect's typical MO"),
}


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------

def _band_lookup(bands, value):
    for key, label, rng in bands:
        if key == value:
            return rng
    return None


def _ml_scores(answers):
    """Returns {suspect_id: probability} using whatever case-context answers
    are available. Empty dict if none are set yet, or if no model is trained."""
    case_answers = {k: v for k, v in answers.items() if k in CASE_FIELDS}
    if not case_answers:
        return {}
    try:
        clf, encoder = ml_utils._load_model()
    except FileNotFoundError:
        return {}

    import pandas as pd
    row = {col: case_answers.get(col, "") for col in ml_utils.FEATURE_COLUMNS}
    df = pd.DataFrame([row])
    X = encoder.transform(df[ml_utils.FEATURE_COLUMNS])
    proba = clf.predict_proba(X)[0]
    classes = clf.classes_
    return {int(sid): float(p) for sid, p in zip(classes, proba)}


def _rule_match(suspect, answers):
    """
    Unified, EQUAL-WEIGHTED rule match across every answered field - both
    case-context (crime type, location, area, time, weapon) and physical
    (gender, age, height, build, hair, tattoo, vehicle). Each answered field
    is worth exactly 1/N of this score, where N is how many rule-matchable
    fields have been answered so far. No field gets special priority - area
    is just one of up to eleven equally-weighted signals here, by design.
    Returns (score 0-1, matched_labels list, hits int, total int).
    """
    hits = 0
    total = 0
    matched = []

    # --- Case-context fields, matched directly against the suspect's typical profile ---
    for field, (attr, label) in CASE_FIELD_TO_SUSPECT_ATTR.items():
        if field in answers:
            total += 1
            if getattr(suspect, attr) == answers[field]:
                hits += 1
                matched.append(label)

    # --- Physical / identifying clues ---
    if "gender" in answers:
        total += 1
        if suspect.gender == answers["gender"]:
            hits += 1
            matched.append("Gender matches")

    if "age_range" in answers:
        total += 1
        rng = _band_lookup(AGE_BANDS, answers["age_range"])
        if rng and rng[0] <= suspect.age <= rng[1]:
            hits += 1
            matched.append("Age range matches")

    if "height_range" in answers:
        total += 1
        rng = _band_lookup(HEIGHT_BANDS, answers["height_range"])
        if rng and rng[0] <= suspect.height_cm <= rng[1]:
            hits += 1
            matched.append("Height matches")

    if "build" in answers:
        total += 1
        if suspect.build == answers["build"]:
            hits += 1
            matched.append("Build matches")

    if "hair_color" in answers:
        total += 1
        if suspect.hair_color == answers["hair_color"]:
            hits += 1
            matched.append("Hair color matches")

    if "has_tattoo_or_scar" in answers:
        total += 1
        wants_mark = answers["has_tattoo_or_scar"] == "YES"
        if suspect.has_tattoo_or_scar == wants_mark:
            hits += 1
            matched.append("Distinguishing mark matches" if wants_mark else "No distinguishing mark, consistent")

    if "vehicle_type" in answers:
        total += 1
        if suspect.vehicle_type == answers["vehicle_type"]:
            hits += 1
            matched.append("Vehicle type matches")

    score = hits / total if total else 0.0
    return score, matched, hits, total


def narrow_suspects(answers, top_n=10):
    """
    Main entry point. `answers` is a dict like:
        {"crime_type": "ROBBERY", "weapon_used": "KNIFE", "gender": "M", ...}
    Returns a ranked list of dicts:
        [{"suspect": <Suspect>, "score": float 0-100, "matched_clues": [...], "ml_confidence": float|None}, ...]
    """
    ml_scores = _ml_scores(answers)
    max_ml = max(ml_scores.values()) if ml_scores else 0.0

    rule_matchable_fields = set(CASE_FIELD_TO_SUSPECT_ATTR.keys()) | CLUE_FIELDS
    has_rule_signal = bool(rule_matchable_fields & answers.keys())
    has_ml_signal = bool(CASE_FIELDS & answers.keys())

    results = []
    for suspect in Suspect.objects.all():
        rule_score, matched, hits, total = _rule_match(suspect, answers)

        raw_ml = ml_scores.get(suspect.id, 0.0)
        ml_component = (raw_ml / max_ml) if max_ml > 0 else 0.0

        if has_rule_signal and has_ml_signal:
            combined = W_RULE * rule_score + W_ML * ml_component
        elif has_rule_signal:
            combined = rule_score
        elif has_ml_signal:
            combined = ml_component
        else:
            combined = 0.0

        if combined <= 0 and not matched:
            continue

        results.append({
            "suspect": suspect,
            "score": round(combined * 100, 1),
            "matched_clues": matched,
            "match_fraction": f"{hits}/{total}" if total else None,
            "ml_confidence": round(raw_ml * 100, 1) if raw_ml else None,
        })

    results.sort(key=lambda r: r["score"], reverse=True)
    return results[:top_n]
