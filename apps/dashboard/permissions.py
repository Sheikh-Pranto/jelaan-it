"""Role-based access control for the dashboard.

Roles (highest first):
  administrator  superuser: everything, including users and the audit log
  manager        group "Manager": inquiries, services, company settings, exports
  support        group "Support": view and update inquiries only
"""
from functools import wraps

from django.conf import settings
from django.contrib.auth.models import Group
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied

SUPPORT, MANAGER, ADMIN = 1, 2, 3
ROLE_CHOICES = [("support", "Support"), ("manager", "Manager"), ("administrator", "Administrator")]


def current_role(user):
    if not (user.is_authenticated and user.is_active and user.is_staff):
        return "none"
    if user.is_superuser:
        return "administrator"
    names = set(user.groups.values_list("name", flat=True))
    if "Manager" in names:
        return "manager"
    if "Support" in names:
        return "support"
    return "none"


def get_role_level(user):
    return {"none": 0, "support": SUPPORT, "manager": MANAGER, "administrator": ADMIN}[current_role(user)]


def apply_role(user, role):
    """Assign a role by syncing group membership (administrators are superusers)."""
    user.groups.clear()
    if role in ("support", "manager"):
        group, _ = Group.objects.get_or_create(name=role.capitalize())
        user.groups.add(group)


def role_required(minimum):
    """View decorator: require a logged-in staff user with at least the given role level."""

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path(), settings.LOGIN_URL)
            if get_role_level(request.user) < minimum:
                raise PermissionDenied
            return view(request, *args, **kwargs)

        return wrapper

    return decorator
