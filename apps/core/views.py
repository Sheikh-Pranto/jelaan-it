from django.shortcuts import render

from apps.analytics.utils import track_pageview
from apps.company.models import CompanyInfo
from apps.services.models import Service


def home(request):
    """Landing page: hero, active services and the contact section."""
    track_pageview(request)
    context = {
        "company": CompanyInfo.objects.first(),
        "services": Service.objects.filter(is_active=True),
    }
    return render(request, "site/home.html", context)


def about(request):
    """About Us page."""
    track_pageview(request)
    context = {
        "company": CompanyInfo.objects.first(),
        "service_count": Service.objects.filter(is_active=True).count(),
    }
    return render(request, "site/about.html", context)
