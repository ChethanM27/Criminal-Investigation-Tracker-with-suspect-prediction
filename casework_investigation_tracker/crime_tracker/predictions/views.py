from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from cases.models import Case
from .models import PredictionRun, SuspectPrediction
from .ml_utils import predict_suspects_for_case


@login_required
@require_POST
def run_prediction(request, case_id):
    case = get_object_or_404(Case, pk=case_id)

    try:
        results = predict_suspects_for_case(case, top_n=5)
    except FileNotFoundError:
        messages.error(request, "Prediction model not trained yet. Run 'python manage.py train_prediction_model' first.")
        return redirect("cases:detail", pk=case.id)
    except ValueError as e:
        messages.error(request, str(e))
        return redirect("cases:detail", pk=case.id)

    run = PredictionRun.objects.create(case=case)
    for r in results:
        SuspectPrediction.objects.create(
            run=run,
            suspect=r["suspect"],
            confidence_score=round(r["confidence"] * 100, 2),  # store as percentage 0-100
            rank=r["rank"],
        )

    messages.success(request, f"Prediction complete: {len(results)} suspects ranked for {case.case_number}.")
    return redirect("cases:detail", pk=case.id)
