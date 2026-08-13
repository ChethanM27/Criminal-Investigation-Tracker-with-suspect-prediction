import json
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import render

from cases.models import Case
from suspects.models import Suspect


@login_required
def home(request):
    total_cases = Case.objects.count()
    open_cases = Case.objects.filter(status__in=["OPEN", "UNDER_INVESTIGATION"]).count()
    closed_cases = Case.objects.filter(status="CLOSED").count()
    cold_cases = Case.objects.filter(status="COLD").count()
    total_suspects = Suspect.objects.count()
    high_risk_suspects = Suspect.objects.filter(risk_level="HIGH").count()

    closure_rate = round((closed_cases / total_cases) * 100, 1) if total_cases else 0

    crime_by_type = list(
        Case.objects.values("crime_type").annotate(count=Count("id")).order_by("-count")
    )
    cases_by_area = list(
        Case.objects.values("area").annotate(count=Count("id")).order_by("-count")[:8]
    )
    cases_by_status = list(
        Case.objects.values("status").annotate(count=Count("id")).order_by("-count")
    )

    recent_cases = Case.objects.select_related("confirmed_suspect").order_by("-date_reported")[:8]

    context = {
        "total_cases": total_cases,
        "open_cases": open_cases,
        "closed_cases": closed_cases,
        "cold_cases": cold_cases,
        "total_suspects": total_suspects,
        "high_risk_suspects": high_risk_suspects,
        "closure_rate": closure_rate,
        "crime_by_type_json": json.dumps(crime_by_type),
        "cases_by_area_json": json.dumps(cases_by_area),
        "cases_by_status_json": json.dumps(cases_by_status),
        "recent_cases": recent_cases,
    }
    return render(request, "dashboard/home.html", context)
