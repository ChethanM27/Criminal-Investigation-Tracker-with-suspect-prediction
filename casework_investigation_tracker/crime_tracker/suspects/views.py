from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404

from .models import Suspect
from cases.models import Case


@login_required
def suspect_list(request):
    qs = Suspect.objects.all()

    crime_type = request.GET.get("crime_type")
    risk = request.GET.get("risk_level")
    q = request.GET.get("q")

    if crime_type:
        qs = qs.filter(primary_crime_type=crime_type)
    if risk:
        qs = qs.filter(risk_level=risk)
    if q:
        qs = qs.filter(first_name__icontains=q) | qs.filter(last_name__icontains=q) | qs.filter(suspect_code__icontains=q)

    context = {
        "suspects": qs[:200],
        "crime_type_choices": Case.CRIME_TYPE_CHOICES,
        "risk_choices": Suspect.RISK_LEVEL_CHOICES,
        "selected_crime_type": crime_type,
        "selected_risk": risk,
        "q": q or "",
    }
    return render(request, "suspects/suspect_list.html", context)


@login_required
def suspect_detail(request, pk):
    suspect = get_object_or_404(Suspect, pk=pk)
    context = {
        "suspect": suspect,
        "confirmed_cases": suspect.confirmed_cases.all(),
        "associates": [a.associate for a in suspect.associates_from.select_related("associate").all()],
    }
    return render(request, "suspects/suspect_detail.html", context)
