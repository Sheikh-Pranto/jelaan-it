from django.core.validators import MaxLengthValidator, MinLengthValidator
from django.db import models

from apps.company.models import phone_validator
from apps.services.models import Service


class Inquiry(models.Model):
    """A contact-form submission from a website visitor."""

    class Status(models.TextChoices):
        NEW = "new", "New"
        IN_PROGRESS = "in_progress", "In progress"
        RESOLVED = "resolved", "Resolved"
        SPAM = "spam", "Spam"

    class Source(models.TextChoices):
        CONTACT_FORM = "contact_form", "Contact form"
        SERVICE_REQUEST = "service_request", "Service request"

    full_name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=20, validators=[phone_validator])
    service = models.ForeignKey(
        Service, null=True, blank=True, on_delete=models.SET_NULL, related_name="inquiries"
    )
    message = models.TextField(
        validators=[MinLengthValidator(10), MaxLengthValidator(2000)]
    )
    source = models.CharField(max_length=20, choices=Source.choices, default=Source.CONTACT_FORM)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NEW)
    internal_notes = models.TextField(blank=True, help_text="Visible to staff only.")
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Inquiries"
        indexes = [models.Index(fields=["status", "-created_at"])]

    def __str__(self):
        return f"{self.full_name} ({self.created_at:%Y-%m-%d})"
