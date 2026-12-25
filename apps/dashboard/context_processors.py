from django.conf import settings

from apps.inquiries.models import Inquiry

from .permissions import current_role, get_role_level


def dashboard_context(request):
    """Expose role information and the unread inquiry count to dashboard templates."""
    if not request.path.startswith("/" + settings.DASHBOARD_URL) or not request.user.is_authenticated:
        return {}
    return {
        "role_level": get_role_level(request.user),
        "role_name": current_role(request.user).title(),
        "new_count": Inquiry.objects.filter(status=Inquiry.Status.NEW).count(),
    }
