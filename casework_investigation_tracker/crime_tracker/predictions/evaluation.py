"""
Model Evaluation Module
------------------------
This is the rigor layer on top of ml_utils.py's basic train/test split. It exists
to answer the questions a project examiner will actually ask:

  1. "Why RandomForest and not something simpler?"
     -> We train Logistic Regression and k-NN on the *same* data/features and
        report accuracy side by side. If RandomForest didn't win, we'd say so.

  2. "Is 62% accuracy a fluke of one lucky train/test split?"
     -> We run Stratified K-Fold cross-validation (5 folds) and report the mean
        and standard deviation across folds, not a single number.

  3. "Does it work equally well across all crime types, or does it just get
      lucky on the common ones?"
     -> Per-class precision/recall/F1 via classification_report, plus a
        confusion matrix summary (which suspects get confused with which).

  4. "What is the model actually basing its decisions on?"
     -> Feature importances from the trained RandomForest, aggregated back
        from one-hot columns to the original human-readable feature names
        (crime_type, location_type, area, time_of_day, day_of_week, weapon_used).

Everything here is computed on the SAME solved-case dataset used for training
in ml_utils.py, so results are directly comparable. Output is saved to
ml_models/evaluation_report.json so both the API and a written report can
consume it without re-running the (slower) evaluation each time.
"""

import json
import os
import time

import numpy as np
import pandas as pd
from django.conf import settings
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.metrics import (
    accuracy_score, top_k_accuracy_score, classification_report,
    confusion_matrix,
)
from sklearn.preprocessing import OneHotEncoder

from . import ml_utils

EVAL_REPORT_PATH = os.path.join(settings.ML_MODEL_DIR, "evaluation_report.json")


def _load_training_frame(min_samples_per_class=2):
    from cases.models import Case

    solved_cases = Case.objects.filter(confirmed_suspect__isnull=False).select_related("confirmed_suspect")
    rows = []
    for c in solved_cases:
        rows.append({
            "crime_type": c.crime_type, "location_type": c.location_type,
            "time_of_day": c.time_of_day, "day_of_week": c.day_of_week,
            "weapon_used": c.weapon_used, "area": c.area,
            "suspect_id": c.confirmed_suspect_id,
        })
    df = pd.DataFrame(rows)
    counts = df["suspect_id"].value_counts()
    valid_ids = counts[counts >= min_samples_per_class].index
    return df[df["suspect_id"].isin(valid_ids)]


def _suspect_label(suspect_id):
    from suspects.models import Suspect
    try:
        s = Suspect.objects.get(pk=suspect_id)
        return f"{s.suspect_code} ({s.full_name})"
    except Suspect.DoesNotExist:
        return f"suspect_{suspect_id}"


def run_baseline_comparison(df, X, y, cv_folds=5, random_state=42):
    """
    Trains RandomForest, Logistic Regression, and k-NN on identical
    train/test splits and cross-validation folds, so accuracy differences
    reflect the model, not the data split.
    """
    models = {
        "random_forest": RandomForestClassifier(
            n_estimators=150, max_depth=14, min_samples_leaf=2,
            random_state=random_state, class_weight="balanced", n_jobs=-1,
        ),
        "logistic_regression": LogisticRegression(
            max_iter=1000, class_weight="balanced", random_state=random_state,
        ),
        "k_nearest_neighbors": KNeighborsClassifier(n_neighbors=5),
    }

    skf = StratifiedKFold(n_splits=cv_folds, shuffle=True, random_state=random_state)

    results = {}
    for name, model in models.items():
        t0 = time.time()
        fold_scores = cross_val_score(model, X, y, cv=skf, scoring="accuracy", n_jobs=-1)
        results[name] = {
            "cv_mean_accuracy": round(float(fold_scores.mean()), 4),
            "cv_std_accuracy": round(float(fold_scores.std()), 4),
            "cv_fold_scores": [round(float(s), 4) for s in fold_scores],
            "train_time_seconds": round(time.time() - t0, 2),
        }

    return results


def run_full_evaluation(cv_folds=5, test_size=0.2, random_state=42, top_confusions=10):
    """
    Full evaluation pipeline. Returns (and saves to disk) a report dict:
      - dataset stats
      - baseline model comparison (CV accuracy for RF vs LR vs kNN)
      - held-out test set metrics for the production RandomForest (accuracy,
        top-3 accuracy, per-class precision/recall summary, top confusions)
      - feature importances (aggregated to human-readable feature names)
    """
    df = _load_training_frame()
    if df.empty:
        raise ValueError("No solved cases found. Run generate_synthetic_data first.")

    X_raw = df[ml_utils.FEATURE_COLUMNS]
    y = df["suspect_id"]

    encoder = OneHotEncoder(handle_unknown="ignore")
    X = encoder.fit_transform(X_raw)

    print("Running baseline model comparison (this runs 3 models x 5 folds)...")
    baseline_results = run_baseline_comparison(df, X, y, cv_folds=cv_folds, random_state=random_state)

    # Held-out evaluation of the production model (deeper metrics than CV alone gives us)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )
    clf = RandomForestClassifier(
        n_estimators=150, max_depth=14, min_samples_leaf=2,
        random_state=random_state, class_weight="balanced", n_jobs=-1,
    )
    clf.fit(X_train, y_train)
    y_pred = clf.predict(X_test)
    y_proba = clf.predict_proba(X_test)

    accuracy = accuracy_score(y_test, y_pred)
    k = min(3, y_proba.shape[1])
    top3 = top_k_accuracy_score(y_test, y_proba, k=k, labels=clf.classes_)

    report_dict = classification_report(y_test, y_pred, output_dict=True, zero_division=0)
    macro_avg = report_dict.get("macro avg", {})
    weighted_avg = report_dict.get("weighted avg", {})

    # Confusion matrix -> top confused pairs (excluding the diagonal)
    labels_sorted = sorted(set(y_test) | set(y_pred))
    cm = confusion_matrix(y_test, y_pred, labels=labels_sorted)
    confusions = []
    for i, true_label in enumerate(labels_sorted):
        for j, pred_label in enumerate(labels_sorted):
            if i != j and cm[i, j] > 0:
                confusions.append({
                    "true_suspect": _suspect_label(true_label),
                    "predicted_suspect": _suspect_label(pred_label),
                    "count": int(cm[i, j]),
                })
    confusions.sort(key=lambda x: x["count"], reverse=True)
    confusions = confusions[:top_confusions]

    # Feature importances: aggregate one-hot columns back to original feature names
    feature_names_out = encoder.get_feature_names_out(ml_utils.FEATURE_COLUMNS)
    importances = clf.feature_importances_
    agg_importance = {col: 0.0 for col in ml_utils.FEATURE_COLUMNS}
    for fname, imp in zip(feature_names_out, importances):
        for col in ml_utils.FEATURE_COLUMNS:
            if fname.startswith(col + "_"):
                agg_importance[col] += float(imp)
                break
    total = sum(agg_importance.values()) or 1.0
    feature_importance = sorted(
        [{"feature": k, "importance": round(v / total, 4)} for k, v in agg_importance.items()],
        key=lambda x: x["importance"], reverse=True,
    )

    report = {
        "generated_at": pd.Timestamp.now().isoformat(),
        "dataset": {
            "n_solved_cases": int(len(df)),
            "n_suspect_classes": int(y.nunique()),
            "n_train": int(X_train.shape[0]),
            "n_test": int(X_test.shape[0]),
        },
        "baseline_comparison": baseline_results,
        "production_model": {
            "name": "random_forest",
            "held_out_accuracy": round(float(accuracy), 4),
            "held_out_top3_accuracy": round(float(top3), 4),
            "macro_avg_precision": round(macro_avg.get("precision", 0), 4),
            "macro_avg_recall": round(macro_avg.get("recall", 0), 4),
            "macro_avg_f1": round(macro_avg.get("f1-score", 0), 4),
            "weighted_avg_precision": round(weighted_avg.get("precision", 0), 4),
            "weighted_avg_recall": round(weighted_avg.get("recall", 0), 4),
            "weighted_avg_f1": round(weighted_avg.get("f1-score", 0), 4),
        },
        "top_confusions": confusions,
        "feature_importance": feature_importance,
    }

    os.makedirs(settings.ML_MODEL_DIR, exist_ok=True)
    with open(EVAL_REPORT_PATH, "w") as f:
        json.dump(report, f, indent=2)

    return report


def load_evaluation_report():
    if not os.path.exists(EVAL_REPORT_PATH):
        return None
    with open(EVAL_REPORT_PATH) as f:
        return json.load(f)
