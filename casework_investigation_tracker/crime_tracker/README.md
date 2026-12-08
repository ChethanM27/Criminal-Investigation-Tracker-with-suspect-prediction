# Casework — Criminal Investigation Tracker with Suspect Prediction

A full-stack investigation management platform with a clue-driven suspect
narrowing engine. Officers log cases, then answer questions about clues as
they gather them (crime type, weapon, physical description, vehicle, etc.)
and the system live-ranks the suspect pool using a hybrid of a trained
machine learning model and transparent, explainable clue matching.

**Important framing:** this is a decision-support tool, not a guilt
detector. It narrows and ranks a suspect list to help direct investigative
effort — it does not and cannot determine guilt. That remains a legal
finding made through due process. Every ranked result shows *why* it
matched, so an investigator can sanity-check the reasoning rather than
trust a black box.

---

## 1. Architecture

| Layer | Technology |
|---|---|
| Backend API | Django 5/6 + Django REST Framework + Simple JWT |
| Machine learning | scikit-learn (RandomForestClassifier), pandas |
| Database | SQLite (dev) — swappable to PostgreSQL/MySQL |
| Frontend | React 19 + Vite, React Router, Framer Motion, Recharts |
| Auth | JWT (access + refresh tokens) |

This is two separate servers running side by side:
- **Django API** on `http://127.0.0.1:8000` (data, auth, ML)
- **React app** on `http://127.0.0.1:5173` (the UI you actually use)

The React app is the primary interface. A legacy set of server-rendered
Django template pages still exists at the same backend (`/cases/`,
`/suspects/`, `/` when visiting port 8000 directly) from an earlier
iteration — they still work, but you should use the React app day-to-day.
The Django `/admin/` panel remains useful for quick bulk data edits.

---

## 2. Project structure

```
crime_tracker/
├── investigation_system/     # Django project settings, URL root, api_urls.py
├── suspects/                  # Suspect model (incl. physical/clue attributes), API
├── cases/                     # Case, Evidence, Witness models + API
├── predictions/                # ML engine
│   ├── ml_utils.py             # Model training & cached inference
│   ├── wizard.py                # Clue-narrowing question schema + hybrid scoring
│   ├── api_views.py             # /api/wizard/* endpoints
│   └── management/commands/
│       ├── generate_synthetic_data.py
│       └── train_prediction_model.py
├── dashboard/                   # Stats API
├── ml_models/                    # Saved trained model (.joblib) — ships pre-trained
├── db.sqlite3                     # Pre-loaded demo database
├── requirements.txt
└── frontend/                       # React app (Vite)
    ├── src/
    │   ├── api/client.js            # Axios instance with JWT auto-refresh
    │   ├── context/AuthContext.jsx
    │   ├── components/               # Layout/sidebar, shared UI
    │   └── pages/
    │       ├── Login.jsx
    │       ├── Dashboard.jsx
    │       ├── Cases.jsx / CaseDetail.jsx / CaseNew.jsx
    │       ├── Suspects.jsx / SuspectDetail.jsx
    │       └── Wizard.jsx           # The clue-narrowing investigate flow
    └── package.json
```

---

## 3. How suspect narrowing works

Two signals combine into one ranked list, re-computed after every answer.

**Design note — this changed from an earlier version, and the reason why
matters:** the first version weighted a trained ML model (55%) against
physical-clue matching (45%). In testing, the ML model's own internal
feature importance turned out to be dominated by `area` (~36% of its
decision-making) — not because area is inherently more criminally
relevant, but because tree-based models mathematically extract more
splitting power from higher-cardinality categorical features (area has 15
possible values vs. 5 for weapon, 4 for time-of-day). That's a known
artifact of how trees handle one-hot categoricals, not good investigative
reasoning, so the scoring was redesigned:

1. **Rule match (70% weight)** — crime type, location type, area, time of
   day, weapon used, AND every physical clue (gender, age range, height,
   build, hair color, marks, vehicle) are each compared directly against a
   suspect's stored profile, with **every answered field contributing
   equally** to the match score. Answer 7 clues and get 5 matches? That
   suspect scores 5/7 on this component, full stop — no single field, no
   matter how many categories it has, can dominate the others.

2. **ML pattern match (30% weight)** — a `RandomForestClassifier` trained
   on solved historical cases, contributing a secondary signal that can
   catch correlations a simple field-by-field match can't (e.g. "burglaries
   with no weapon at night" as a combined pattern, not just three separate
   facts). Deliberately kept as a minority weight given the cardinality
   bias above.

Every result shows its **match fraction** (e.g. "5/7 clues") alongside the
percentage score, and every matched field — case-context or physical —
appears as an explanation tag. The wizard re-runs this after every single
answer, so the ranked list visibly reorders as the investigator gathers
more information, and you can click any previously-answered clue chip to
jump back and revise it.

On the bundled synthetic dataset (150 suspects, 2,200 solved cases), the
RandomForest component alone (before blending) scores:
- **~62% top-1 accuracy**, **~80% top-3 accuracy**
- Random guessing among 150 suspects would score ~0.7% — the model is
  learning real patterns, not noise

> The dataset is **synthetic** (Faker + rule-based MO profiles), since real
> case/suspect data isn't available for a student/demo project. The
> pipeline works identically on real data. See `MODEL_CARD.md` for why
> real suspect-linkage data specifically isn't publicly available, and
> what that means for interpreting these numbers.

---

## 3a. Evaluation methodology (for your project report/viva)

> **Note:** the baseline comparison, cross-validation, and feature
> importance figures below describe the RandomForest component in
> isolation (as scikit-learn evaluates it) — they predate, and are
> unaffected by, the rule-match/ML blending change described in section 3.
> The feature-importance finding (area dominating at ~36%) is exactly what
> motivated giving the ML component a minority (30%) weight rather than
> trusting it as the primary signal.

A single accuracy number from one train/test split is not a rigorous
evaluation — it can be a fluke of how the data happened to split. This
project instead runs:

```bash
python manage.py evaluate_prediction_model
```

which produces `ml_models/evaluation_report.json` and is also viewable in
the app itself under **Model Insights**. It covers:

**1. Baseline model comparison.** RandomForest is compared against Logistic
Regression and k-Nearest Neighbors on identical features, using 5-fold
stratified cross-validation (not a single split):

| Model | CV mean accuracy | Std dev |
|---|---|---|
| Random Forest | 61.0% | ± 1.6% |
| Logistic Regression | 61.8% | ± 1.7% |
| k-Nearest Neighbors | 55.3% | ± 2.1% |

**Honest finding:** Random Forest and Logistic Regression are
*statistically indistinguishable* here — their confidence intervals
overlap. k-NN clearly trails both. This is a genuinely useful result to
report: it means the choice of Random Forest over Logistic Regression
isn't justified by raw accuracy, but by other properties — no feature
scaling required, native multi-class probability output well-suited to
ranking, robustness to the categorical/one-hot feature space, and built-in
feature importances for explainability (used directly in Model Insights
and to justify the wizard's clue weighting). If your examiner asks "why
not just use logistic regression, it's simpler" — this table is your
answer, and it's a stronger answer than pretending RandomForest just won.

**2. Held-out test set metrics**, beyond raw accuracy: macro/weighted
precision, recall, and F1 (so classes with fewer examples aren't hidden
by the average), plus top-3 accuracy.

**3. Confusion analysis** — which specific suspects the model mixes up
most often, and (unsurprisingly, given the feature importance below) it's
almost always suspects who share the same area and crime type.

**4. Feature importance** — which case attributes actually drive
predictions, aggregated back from one-hot columns to original features:

| Feature | Importance |
|---|---|
| Area | ~36% |
| Time of day | ~18% |
| Crime type | ~15% |
| Location type | ~10% |
| Day of week | ~10% |
| Weapon used | ~10% |

Area dominates because the synthetic data generator ties each suspect to
a home area and biases their crimes toward it — this is worth stating
explicitly as a **known limitation of synthetic data**: a model trained on
real data might distribute importance differently. Reporting this
honestly is stronger than hiding it.

### Limitations (state these in your report — examiners respect honesty over overclaiming)

- **Suspect-to-crime linkage data is inherently synthetic.** Real datasets
  of "which specific person committed which specific historical crime"
  are not publicly available for obvious privacy/legal reasons — this is
  exactly the sensitive information police departments don't publish. Open
  crime datasets (Chicago, UK Police, NIBRS) give incident-level data
  (type, location, time, arrest outcome) but not confirmed
  suspect-identity linkage across multiple cases. This is a structural
  limitation of the problem, not a shortcut taken for convenience — and is
  worth stating plainly rather than glossing over.
- Accuracy is measured against a **closed world** of 150 known suspects.
  A first-time offender with no prior record cannot be predicted by this
  system by construction — it can only rank *known* suspects.
- Class imbalance: some suspects have many linked cases, others very few
  (down to the `min_samples_per_class=2` cutoff), which is part of why
  macro-averaged metrics matter more here than plain accuracy.

---

## 4. Setup

### Backend (Django API)

```bash
cd crime_tracker
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Already applied in the bundled db.sqlite3, but if you start fresh:
python manage.py migrate
python manage.py generate_synthetic_data --suspects 150 --cases 2200 --unsolved 50
python manage.py train_prediction_model
python manage.py evaluate_prediction_model    # optional, populates Model Insights page

python manage.py createsuperuser     # or use the bundled admin/admin12345
python manage.py runserver           # http://127.0.0.1:8000
```

### Frontend (React app)

Open a **second terminal** (keep the Django server running in the first):

```bash
cd crime_tracker/frontend
npm install
cp .env.example .env             # points the app at http://127.0.0.1:8000/api
npm run dev                       # http://127.0.0.1:5173
```

Open **http://127.0.0.1:5173** and log in.

### Demo login
```
Username: admin
Password: admin12345
```

---

## 5. Using the app

1. **Dashboard** — case volume, crime-type breakdown, hotspot areas, status split
2. **Cases** — browse/search/filter, file a new case
3. **Case detail** — for an unsolved case, click **Investigate this case**
4. **Investigate wizard** — answer clues one at a time; the ranked suspect
   list updates live on the right, each result showing a confidence score
   and the specific clues that matched. Click **Confirm as suspect** to
   open the confirmation panel — this requires a written justification and,
   if you're logged in as a plain Officer rather than a Supervisor, is
   locked entirely (see 5a below). This is deliberate: no one-click
   accusations, and no unilateral case closure.
5. **Suspects** — browse the suspect database, including physical/identifying
   attributes used by the wizard
6. **Investigate** (no case) — you can also run the wizard freestanding
   (`/investigate` with no case attached) to explore "who fits this
   profile" without it being tied to a specific case file
7. **Django admin** (`http://127.0.0.1:8000/admin/`) — direct data
   management, useful for bulk edits or adding real records
8. **Model Insights** — the evaluation report (baseline comparison,
   cross-validation, feature importance, confusion analysis) rendered as an
   in-app page

---

## 5a. Roles & accountability

This is built as software a real department could plausibly use, which
means confirming a suspect can't be a one-click action by anyone logged in.

- **Officer** (default role): can create cases, run the investigate wizard,
  view everything. Cannot finalize a suspect confirmation.
- **Supervisor / Admin**: everything an Officer can do, plus finalizing a
  suspect confirmation — which requires a written justification (20+
  characters) and permanently closes the case.

Every login, prediction run, case creation, and suspect confirmation is
recorded in an append-only audit log, visible on each case's **Activity
Log** panel. Audit records cannot be edited or deleted through the
application or the Django admin — they're read-only by design.

Demo accounts:
```
admin / admin12345        (Supervisor, badge SGT-001)
officer1 / officer12345   (Officer, badge OFC-142 — cannot confirm suspects)
```

To promote or configure a real user:
```bash
python manage.py set_officer_role <username> SUPERVISOR --badge "SGT-002"
```

See **`MODEL_CARD.md`** for the full accountability, fairness, and
responsible-use documentation — read this before treating any part of this
project as more than a demonstration.

---

## 6. Retraining on new data

If you add real cases through the admin panel and confirm suspects on
enough of them, retrain to pick up the new patterns:

```bash
python manage.py train_prediction_model
python manage.py evaluate_prediction_model
```

To regenerate the synthetic dataset from scratch:

```bash
python manage.py generate_synthetic_data --wipe --suspects 150 --cases 2500 --unsolved 50
python manage.py train_prediction_model
```

**Note on model size:** the RandomForest is intentionally capped
(`max_depth=14`, `n_estimators=150`) to keep the saved model around 80MB
instead of growing unbounded with fully-deep trees (which produced a
600MB+ file with no accuracy benefit). The trained model is also cached
in memory after first load — the very first prediction after a server
restart takes under a second, every one after that is ~15-20ms.

**Note on scikit-learn version:** `requirements.txt` pins
`scikit-learn==1.8.0` exactly, matching the version the bundled model was
trained with. A newer scikit-learn can usually still load the pickle but
prints a version-mismatch warning; pinning avoids that entirely. If you
retrain the model yourself, you can safely relax this pin.

---

## 6a. Running tests

```bash
python manage.py test predictions
```

15 tests covering: model loading behaves correctly (including a clear
error if untrained), clue-matching is deterministic, wizard API endpoints
respond correctly and reject unauthenticated requests, confirming a
suspect requires both a justification and a supervisor role, and every
confirmation produces a matching audit trail entry. Not exhaustive, but
covers the paths that would silently break either functionality or
accountability if they regressed.

---

## 7. Production notes

This ships configured for local development. Before deploying anywhere
public:
- Set `DEBUG = False` in `investigation_system/settings.py`
- Set a real `SECRET_KEY` (environment variable, not committed)
- Set `ALLOWED_HOSTS` to your real domain
- Set `CORS_ALLOWED_ORIGINS` to your real frontend origin (the current
  `CORS_ALLOW_ALL_ORIGINS = DEBUG` setting is dev-only and permissive)
- Swap SQLite for PostgreSQL for concurrent write safety
- Build the frontend for production: `cd frontend && npm run build`,
  then serve the `dist/` folder (e.g. via Nginx, or Django's
  `whitenoise`/static files if you want one deployable unit)
- Put the Django API behind a real WSGI/ASGI server (gunicorn/uvicorn),
  not `manage.py runserver`

### Responsible deployment (beyond the technical checklist)

The technical steps above make this *deployable*. They do not make it
*appropriate to deploy* for real law enforcement use. That gap is real and
should not be glossed over in a project report. At minimum, real use would
require:

- Retraining on real department data, with a documented, lawful process
  for how that data was sourced and what suspect-identity ground truth
  actually means in that context
- An independent bias/fairness audit before deployment (see
  `MODEL_CARD.md` for why the current feature-importance results — area
  dominating predictions — are exactly the pattern that audit would need
  to scrutinize)
- Legal review against the specific jurisdiction's data protection,
  anti-discrimination, and criminal procedure law
- A published policy for what happens when the tool surfaces someone
  wrongly, including a way for that person to contest it
- Ongoing monitoring, not a one-time audit — bias in these systems tends
  to emerge and compound over time as confirmed cases feed back into
  future training data

This project implements the *engineering patterns* responsible deployment
would need (audit trails, mandatory human justification, role separation,
explicit fairness documentation) — it does not, and cannot, substitute for
the legal and organizational process real deployment requires. Treat it as
a demonstration of how those patterns are built, not as a decision made
on any live person's behalf.

---

## 8. Possible extensions

- Per-prediction SHAP values (not just global feature importance) so each
  individual wizard result can show its own explanation, not just the
  model's overall tendencies
- Known-associate network graph (data model already supports it via
  `KnownAssociate`)
- Swap SQLite → PostgreSQL + PostGIS for real geospatial hotspot mapping
- Calibrate the synthetic case-attribute *distributions* (crime type
  frequency, time-of-day patterns) against real published crime
  statistics, even though suspect-identity linkage must stay synthetic
- CI pipeline running `manage.py test` + a model-accuracy regression
  check on every commit
