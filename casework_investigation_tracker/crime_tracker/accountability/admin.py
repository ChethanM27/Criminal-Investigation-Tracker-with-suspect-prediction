from django.contrib import admin
from .models import OfficerProfile, AuditLog, SuspectConfirmation


@admin.register(OfficerProfile)
class OfficerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "badge_number", "role", "department")
    list_filter = ("role",)


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "actor", "action", "target_type", "target_id", "ip_address")
    list_filter = ("action", "target_type")
    readonly_fields = [f.name for f in AuditLog._meta.fields]  # audit records are never edited

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(SuspectConfirmation)
class SuspectConfirmationAdmin(admin.ModelAdmin):
    list_display = ("case", "suspect", "confirmed_by", "confirmed_at", "confidence_score_at_confirmation")
    readonly_fields = [f.name for f in SuspectConfirmation._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
