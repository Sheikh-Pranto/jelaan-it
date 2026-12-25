"""Root URL configuration.

/            public website (served by Django templates)
/dashboard/  custom admin dashboard (path configurable via DASHBOARD_URL)
/api/v1/     versioned JSON API
"""
from django.conf import settings
from django.urls import include, path

urlpatterns = [
    path("", include("apps.core.urls")),
    path(settings.DASHBOARD_URL, include("apps.dashboard.urls")),
    path("api/v1/services/", include("apps.services.urls")),
    path("api/v1/company/", include("apps.company.urls")),
    path("api/v1/track/", include("apps.analytics.urls")),
    path("api/v1/inquiries/", include("apps.inquiries.urls")),
]

if settings.ENABLE_DJANGO_ADMIN:
    # Optional: the stock Django admin, hidden behind a custom path.
    from django.contrib import admin

    urlpatterns.append(path(settings.ADMIN_URL, admin.site.urls))
