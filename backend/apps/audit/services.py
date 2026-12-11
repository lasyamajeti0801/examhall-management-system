from .models import AuditLog


def get_client_ip(request):
    if not request:
        return None
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_audit_event(
    *,
    action: str,
    resource_type: str,
    resource_id: str = "",
    actor=None,
    institution=None,
    details=None,
    request=None,
):
    """Persist an immutable audit trail record."""
    if institution is None and actor is not None and getattr(actor, "institution_id", None):
        institution = actor.institution
    AuditLog.objects.create(
        institution=institution,
        actor=actor if (actor and getattr(actor, "is_authenticated", False)) else None,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id or ""),
        details=details or {},
        ip_address=get_client_ip(request),
        user_agent=(request.META.get("HTTP_USER_AGENT", "")[:500] if request else ""),
    )
