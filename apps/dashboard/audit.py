from rest_framework.throttling import BaseThrottle

from .models import AuditLog


def record(request, action, target="", details="", user=None):
    """Write an audit entry. `user` overrides the request user (e.g. during login)."""
    actor = user or getattr(request, "user", None)
    if actor is not None and not getattr(actor, "is_authenticated", False):
        actor = None
    ip = BaseThrottle().get_ident(request) if request is not None else None
    AuditLog.objects.create(
        user=actor,
        username=actor.get_username() if actor else "",
        action=action,
        target=str(target)[:255],
        details=str(details)[:500],
        ip_address=ip or None,
    )
