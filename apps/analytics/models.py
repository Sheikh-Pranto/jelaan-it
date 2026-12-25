from django.db import models

from apps.services.models import Service


class AnalyticsEvent(models.Model):
    """One privacy-friendly analytics event. No raw IP address or cookie is stored."""

    class Type(models.TextChoices):
        PAGEVIEW = "pageview", "Page view"
        CLICK = "click", "Button click"
        SERVICE_VIEW = "service_view", "Service details opened"
        SERVICE_REQUEST = "service_request", "Get service clicked"

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    event_type = models.CharField(max_length=20, choices=Type.choices, db_index=True)
    visitor_id = models.CharField(max_length=32, db_index=True)  # Salted daily hash, not reversible.
    path = models.CharField(max_length=200, blank=True)
    label = models.CharField(max_length=60, blank=True)
    service = models.ForeignKey(Service, null=True, blank=True, on_delete=models.SET_NULL, related_name="events")
    referrer_host = models.CharField(max_length=120, blank=True)
    device = models.CharField(max_length=10, blank=True)
    browser = models.CharField(max_length=20, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["event_type", "-created_at"])]

    def __str__(self):
        return f"{self.event_type} {self.label or self.path}"


class LiveVisitor(models.Model):
    """Last-seen marker used to show how many people are on the website right now."""

    visitor_id = models.CharField(max_length=32, primary_key=True)
    path = models.CharField(max_length=200, blank=True)
    last_seen = models.DateTimeField(db_index=True)
