from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db.models import Count

from cases.models import Case
from suspects.models import Suspect


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def dashboard_stats(request):
    total_cases = Case.objects.count()
    open_cases = Case.objects.filter(status__in=["OPEN", "UNDER_INVESTIGATION"]).count()
    closed_cases = Case.objects.filter(status="CLOSED").count()
    cold_cases = Case.objects.filter(status="COLD").count()
    total_suspects = Suspect.objects.count()
    high_risk_suspects = Suspect.objects.filter(risk_level="HIGH").count()
    closure_rate = round((closed_cases / total_cases) * 100, 1) if total_cases else 0

    crime_by_type = list(Case.objects.values("crime_type").annotate(count=Count("id")).order_by("-count"))
    cases_by_area = list(Case.objects.values("area").annotate(count=Count("id")).order_by("-count")[:8])
    cases_by_status = list(Case.objects.values("status").annotate(count=Count("id")).order_by("-count"))

    recent_cases = list(
        Case.objects.select_related("confirmed_suspect")
        .order_by("-date_reported")[:8]
        .values(
            "id", "case_number", "title", "crime_type", "area", "status", "date_reported",
            "confirmed_suspect__first_name", "confirmed_suspect__last_name",
        )
    )

    return Response({
        "total_cases": total_cases,
        "open_cases": open_cases,
        "closed_cases": closed_cases,
        "cold_cases": cold_cases,
        "total_suspects": total_suspects,
        "high_risk_suspects": high_risk_suspects,
        "closure_rate": closure_rate,
        "crime_by_type": crime_by_type,
        "cases_by_area": cases_by_area,
        "cases_by_status": cases_by_status,
        "recent_cases": recent_cases,
    })
