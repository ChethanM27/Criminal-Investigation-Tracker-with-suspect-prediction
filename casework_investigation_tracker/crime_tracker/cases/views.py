from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect

from .models import Case
from .forms import CaseForm


@login_required
def case_list(request):
    qs = Case.objects.select_related("confirmed_suspect").all()

    status = request.GET.get("status")
    crime_type = request.GET.get("crime_type")
    q = request.GET.get("q")

    if status:
        qs = qs.filter(status=status)
    if crime_type:
        qs = qs.filter(crime_type=crime_type)
    if q:
        qs = qs.filter(title__icontains=q) | qs.filter(case_number__icontains=q) | qs.filter(area__icontains=q)

    context = {
        "cases": qs[:200],
        "status_choices": Case.STATUS_CHOICES,
        "crime_type_choices": Case.CRIME_TYPE_CHOICES,
        "selected_status": status,
        "selected_crime_type": crime_type,
        "q": q or "",
    }
    return render(request, "cases/case_list.html", context)


@login_required
def case_detail(request, pk):
    case = get_object_or_404(Case.objects.select_related("confirmed_suspect"), pk=pk)
    context = {
        "case": case,
        "evidence_items": case.evidence_items.all(),
        "witnesses": case.witnesses.all(),
        "prediction_runs": case.prediction_runs.order_by("-run_at")[:5],
    }
    return render(request, "cases/case_detail.html", context)


@login_required
def case_create(request):
    if request.method == "POST":
        form = CaseForm(request.POST)
        if form.is_valid():
            case = form.save()
            messages.success(request, f"Case {case.case_number} created successfully.")
            return redirect("cases:detail", pk=case.pk)
    else:
        form = CaseForm()
    return render(request, "cases/case_form.html", {"form": form})
