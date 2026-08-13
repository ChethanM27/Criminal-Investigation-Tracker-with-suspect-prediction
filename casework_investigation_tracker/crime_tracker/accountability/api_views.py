from itertools import chain

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import AuditLog, SuspectConfirmation
from .serializers import OfficerProfileSerializer, AuditLogSerializer, SuspectConfirmationSerializer
from .utils import log_action


class AuditingTokenObtainPairView(TokenObtainPairView):
    """Same as SimpleJWT's login view, but records a LOGIN audit entry on
    success. JWT auth has no built-in login signal (unlike session auth), so
    this has to be explicit."""

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200:
            from django.contrib.auth.models import User
            username = request.data.get("username")
            user = User.objects.filter(username=username).first()
            if user:
                AuditLog.objects.create(
                    actor=user, action="LOGIN",
                    ip_address=request.META.get("REMOTE_ADDR"),
                )
        return response


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me(request):
    profile = getattr(request.user, "officer_profile", None)
    data = OfficerProfileSerializer(profile).data if profile else {}
    data["username"] = request.user.username
    return Response(data)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def case_activity(request, case_id):
    """Unified, time-ordered activity feed for a case: audit log entries plus
    the formal suspect-confirmation record if one exists. This is what an
    oversight review (or a defense attorney, or an internal affairs inquiry)
    would actually want to see: exactly who touched this case and when."""
    logs = AuditLog.objects.filter(target_type="Case", target_id=case_id)
    confirmations = SuspectConfirmation.objects.filter(case_id=case_id).select_related("confirmed_by", "suspect")

    log_entries = [
        {"type": "audit", "timestamp": e.created_at, "data": AuditLogSerializer(e).data}
        for e in logs
    ]
    confirmation_entries = [
        {"type": "confirmation", "timestamp": e.confirmed_at, "data": SuspectConfirmationSerializer(e).data}
        for e in confirmations
    ]
    combined = sorted(chain(log_entries, confirmation_entries), key=lambda x: x["timestamp"], reverse=True)
    for entry in combined:
        entry["timestamp"] = entry["timestamp"].isoformat()

    return Response({"activity": combined})
