from .models import AuditLog


def log_action(request, action, target_type="", target_id=None, metadata=None):
    """Central place every view calls to record an audit entry. Keeping this
    as one function makes it easy to guarantee every sensitive action is
    logged consistently, and easy to extend later (e.g. write-once storage,
    external SIEM forwarding) without touching every call site."""
    ip = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip() or request.META.get("REMOTE_ADDR")
    return AuditLog.objects.create(
        actor=request.user if request.user.is_authenticated else None,
        action=action,
        target_type=target_type,
        target_id=target_id,
        metadata=metadata or {},
        ip_address=ip or None,
    )
