"""Root URL configuration. API routes are versioned under /api/v1/."""
from django.contrib import admin
from django.urls import include, path

from django.conf import settings

admin.site.site_header = "Jelaan IT Administration"
admin.site.site_title = "Jelaan IT Admin"
admin.site.index_title = "Dashboard"

urlpatterns = [
    path(settings.ADMIN_URL, admin.site.urls),
    path("api/v1/services/", include("apps.services.urls")),
    path("api/v1/company/", include("apps.company.urls")),
    path("api/v1/inquiries/", include("apps.inquiries.urls")),
]
