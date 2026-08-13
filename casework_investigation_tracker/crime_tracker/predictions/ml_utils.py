"""
ML core for the Suspect Prediction module.

Approach
--------
We treat this as a multi-class classification problem: given the features of a
crime (crime_type, location_type, time_of_day, day_of_week, weapon_used, area),
predict which known suspect (by ID) most likely committed it, based on patterns
learned from historically SOLVED cases (i.e. cases with a confirmed_suspect).

This mirrors real investigative reasoning: repeat offenders tend to have a
consistent Modus Operandi (MO) - similar crime type, location type, time of day,
weapon, and area. A RandomForestClassifier is well suited here because:
  - It handles categorical/one-hot features well
  - It's robust to noise (not every case matches a suspect's MO perfectly)
  - It naturally outputs class probabilities, which we use as confidence scores
  - It's easy to explain in a viva/defense (feature importances, decision trees)
"""

import os
import joblib
import pandas as pd
from django.conf import settings
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import OneHotEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, top_k_accuracy_score

FEATURE_COLUMNS = [
    "crime_type", "location_type", "time_of_day", "day_of_week", "weapon_used", "area",
]

MODEL_PATH = os.path.join(settings.ML_MODEL_DIR, "suspect_predictor.joblib")
ENCODER_PATH = os.path.join(settings.ML_MODEL_DIR, "feature_encoder.joblib")


def _cases_to_dataframe(cases_qs):
    rows = []
    for c in cases_qs:
        rows.append({
            "crime_type": c.crime_type,
            "location_type": c.location_type,
            "time_of_day": c.time_of_day,
            "day_of_week": c.day_of_week,
            "weapon_used": c.weapon_used,
            "area": c.area,
            "suspect_id": c.confirmed_suspect_id,
        })
    return pd.DataFrame(rows)


def train_model(min_samples_per_class=2, test_size=0.2, random_state=42, verbose=True):
    """
    Trains a RandomForestClassifier on all solved cases (Case.confirmed_suspect is set)
    and persists the model + encoder to disk. Returns a dict of training metrics.
    """
    from cases.models import Case  # local import to avoid app-loading issues

    solved_cases = Case.objects.filter(confirmed_suspect__isnull=False).select_related("confirmed_suspect")
    df = _cases_to_dataframe(solved_cases)

    if df.empty:
        raise ValueError("No solved cases found. Run generate_synthetic_data first, or confirm suspects on real cases.")

    # Drop suspects with too few examples (can't be learned reliably / breaks stratified split)
    counts = df["suspect_id"].value_counts()
    valid_ids = counts[counts >= min_samples_per_class].index
    df = df[df["suspect_id"].isin(valid_ids)]

    X_raw = df[FEATURE_COLUMNS]
    y = df["suspect_id"]

    encoder = OneHotEncoder(handle_unknown="ignore")
    X = encoder.fit_transform(X_raw)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )

    clf = RandomForestClassifier(
        n_estimators=150,
        max_depth=14,
        min_samples_leaf=2,
        random_state=random_state,
        class_weight="balanced",
        n_jobs=-1,
    )
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)
    acc = accuracy_score(y_test, y_pred)

    # Top-3 accuracy: is the true suspect within our top-3 ranked predictions?
    try:
        proba = clf.predict_proba(X_test)
        k = min(3, proba.shape[1])
        top3_acc = top_k_accuracy_score(y_test, proba, k=k, labels=clf.classes_)
    except Exception:
        top3_acc = None

    os.makedirs(settings.ML_MODEL_DIR, exist_ok=True)
    joblib.dump(clf, MODEL_PATH)
    joblib.dump(encoder, ENCODER_PATH)

    metrics = {
        "n_training_cases": int(X_train.shape[0]),
        "n_test_cases": int(X_test.shape[0]),
        "n_suspect_classes": int(len(valid_ids)),
        "accuracy": round(float(acc), 4),
        "top3_accuracy": round(float(top3_acc), 4) if top3_acc is not None else None,
    }

    if verbose:
        print("Training complete:", metrics)

    return metrics


_MODEL_CACHE = {"clf": None, "encoder": None}


def _load_model():
    if _MODEL_CACHE["clf"] is not None:
        return _MODEL_CACHE["clf"], _MODEL_CACHE["encoder"]

    if not (os.path.exists(MODEL_PATH) and os.path.exists(ENCODER_PATH)):
        raise FileNotFoundError(
            "Model not found. Run: python manage.py train_prediction_model"
        )
    clf = joblib.load(MODEL_PATH)
    encoder = joblib.load(ENCODER_PATH)
    _MODEL_CACHE["clf"] = clf
    _MODEL_CACHE["encoder"] = encoder
    return clf, encoder


def predict_suspects_for_case(case, top_n=5):
    """
    Given a Case instance, returns a ranked list of the top_n most likely suspects:
        [{"suspect_id": int, "confidence": float}, ...]
    sorted by descending confidence. Confidence is the model's class probability.
    """
    from suspects.models import Suspect  # local import

    clf, encoder = _load_model()

    row = pd.DataFrame([{
        "crime_type": case.crime_type,
        "location_type": case.location_type,
        "time_of_day": case.time_of_day,
        "day_of_week": case.day_of_week,
        "weapon_used": case.weapon_used,
        "area": case.area,
    }])

    X = encoder.transform(row[FEATURE_COLUMNS])
    proba = clf.predict_proba(X)[0]
    classes = clf.classes_

    ranked = sorted(zip(classes, proba), key=lambda x: x[1], reverse=True)[:top_n]

    results = []
    suspect_map = {s.id: s for s in Suspect.objects.filter(id__in=[int(sid) for sid, _ in ranked])}
    for rank, (suspect_id, confidence) in enumerate(ranked, start=1):
        suspect = suspect_map.get(int(suspect_id))
        if suspect is None:
            continue
        results.append({
            "rank": rank,
            "suspect": suspect,
            "confidence": float(confidence),
        })
    return results
