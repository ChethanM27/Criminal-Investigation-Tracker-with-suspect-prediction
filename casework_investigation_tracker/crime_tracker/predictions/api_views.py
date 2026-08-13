from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status as http_status

from suspects.serializers import SuspectSerializer
from cases.models import Case
from accountability.permissions import IsSupervisorOrAdmin
from accountability.utils import log_action
from accountability.models import SuspectConfirmation
from .models import PredictionRun, SuspectPrediction
from . import wizard
from .serializers import WizardAnswersSerializer, WizardConfirmSerializer


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def wizard_questions(request):
    return Response({"questions": wizard.get_questions()})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def wizard_narrow(request):
    serializer = WizardAnswersSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    answers = {k: v for k, v in serializer.validated_data["answers"].items() if v}
    case_id = serializer.validated_data.get("case_id")

    results = wizard.narrow_suspects(answers, top_n=10)

    payload = []
    for r in results:
        payload.append({
            "suspect": SuspectSerializer(r["suspect"], context={"request": request}).data,
            "score": r["score"],
            "matched_clues": r["matched_clues"],
            "match_fraction": r["match_fraction"],
            "ml_confidence": r["ml_confidence"],
        })

    # Log every prediction run tied to a real case - oversight needs to know
    # who ran a search against whom, not just who confirmed a suspect.
    if case_id:
        log_action(
            request, "PREDICTION_RUN", target_type="Case", target_id=case_id,
            metadata={"answers": answers, "n_results": len(payload)},
        )

    return Response({
        "results": payload,
        "answers_used": answers,
    })


@api_view(["POST"])
@permission_classes([IsAuthenticated, IsSupervisorOrAdmin])
def wizard_confirm(request):
    """
    Finalizes a suspect confirmation. Deliberately restricted to supervisors/
    admins (see IsSupervisorOrAdmin) and requires a written justification -
    this is the single most consequential action in the system (it closes a
    case and formally attributes a suspect), so it gets the most scrutiny:
    permission-gated, justification-required, and fully audit-logged with a
    snapshot of exactly what evidence the wizard was showing at the time.
    """
    serializer = WizardConfirmSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    try:
        case = Case.objects.get(pk=data["case_id"])
    except Case.DoesNotExist:
        return Response({"detail": "Case not found."}, status=http_status.HTTP_404_NOT_FOUND)

    answers = data.get("answers") or {}
    results = wizard.narrow_suspects(answers, top_n=10) if answers else []

    run = PredictionRun.objects.create(case=case, model_version="wizard_hybrid_v1")
    confidence_at_confirmation = None
    for idx, r in enumerate(results, start=1):
        SuspectPrediction.objects.create(
            run=run, suspect=r["suspect"], confidence_score=r["score"], rank=idx,
        )
        if r["suspect"].id == data["suspect_id"]:
            confidence_at_confirmation = r["score"]

    SuspectConfirmation.objects.create(
        case=case, suspect_id=data["suspect_id"], confirmed_by=request.user,
        justification=data["justification"], wizard_answers_snapshot=answers,
        confidence_score_at_confirmation=confidence_at_confirmation,
    )

    case.confirmed_suspect_id = data["suspect_id"]
    case.status = "CLOSED"
    case.save(update_fields=["confirmed_suspect", "status"])

    log_action(
        request, "SUSPECT_CONFIRMED", target_type="Case", target_id=case.id,
        metadata={"suspect_id": data["suspect_id"], "justification": data["justification"]},
    )
    log_action(
        request, "CASE_STATUS_CHANGED", target_type="Case", target_id=case.id,
        metadata={"new_status": "CLOSED"},
    )

    return Response({"detail": "Suspect confirmed and case closed.", "case_id": case.id})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def model_evaluation(request):
    from .evaluation import load_evaluation_report
    report = load_evaluation_report()
    if report is None:
        return Response(
            {"detail": "No evaluation report found. Run: python manage.py evaluate_prediction_model"},
            status=http_status.HTTP_404_NOT_FOUND,
        )
    return Response(report)
