from rest_framework import generics, filters
from .models import Case
from .serializers import CaseListSerializer, CaseDetailSerializer, CaseCreateSerializer
from accountability.utils import log_action


class CaseListCreateView(generics.ListCreateAPIView):
    queryset = Case.objects.select_related("confirmed_suspect").all()
    filter_backends = [filters.SearchFilter]
    search_fields = ["case_number", "title", "area"]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return CaseCreateSerializer
        return CaseListSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        status = self.request.query_params.get("status")
        crime_type = self.request.query_params.get("crime_type")
        if status:
            qs = qs.filter(status=status)
        if crime_type:
            qs = qs.filter(crime_type=crime_type)
        return qs

    def perform_create(self, serializer):
        case = serializer.save()
        log_action(self.request, "CASE_CREATED", target_type="Case", target_id=case.id,
                    metadata={"case_number": case.case_number})


class CaseDetailView(generics.RetrieveUpdateAPIView):
    queryset = Case.objects.select_related("confirmed_suspect").all()
    serializer_class = CaseDetailSerializer
