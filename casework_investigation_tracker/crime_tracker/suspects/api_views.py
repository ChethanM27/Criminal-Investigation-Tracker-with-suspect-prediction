from rest_framework import generics, filters
from .models import Suspect
from .serializers import SuspectSerializer


class SuspectListView(generics.ListAPIView):
    queryset = Suspect.objects.all()
    serializer_class = SuspectSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["first_name", "last_name", "suspect_code"]

    def get_queryset(self):
        qs = super().get_queryset()
        crime_type = self.request.query_params.get("crime_type")
        risk_level = self.request.query_params.get("risk_level")
        if crime_type:
            qs = qs.filter(primary_crime_type=crime_type)
        if risk_level:
            qs = qs.filter(risk_level=risk_level)
        return qs


class SuspectDetailView(generics.RetrieveAPIView):
    queryset = Suspect.objects.all()
    serializer_class = SuspectSerializer
