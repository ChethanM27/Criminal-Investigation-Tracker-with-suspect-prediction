from rest_framework.permissions import BasePermission


class IsSupervisorOrAdmin(BasePermission):
    """Only supervisors/admins may finalize a suspect confirmation. Regular
    officers can run the investigate wizard freely, but the consequential,
    case-closing action requires sign-off from someone with that authority -
    mirroring how real case closure workflows require supervisor approval."""

    message = "Confirming a suspect requires supervisor or administrator authorization."

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        profile = getattr(request.user, "officer_profile", None)
        return bool(profile and profile.can_confirm_suspects)
