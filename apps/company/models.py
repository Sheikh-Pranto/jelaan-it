from django.core.validators import RegexValidator
from django.db import models

phone_validator = RegexValidator(
    regex=r"^\+?[0-9\s\-]{7,20}$",
    message="Enter a valid phone number (digits, spaces, dashes, optional leading +).",
)


class CompanyInfo(models.Model):
    """Singleton record holding public contact details, editable from the admin."""

    company_name = models.CharField(max_length=120, default="Jelaan IT")
    tagline = models.CharField(max_length=200, blank=True)
    email = models.EmailField()
    phone = models.CharField(max_length=20, validators=[phone_validator])
    whatsapp_number = models.CharField(max_length=20, validators=[phone_validator])
    customer_care_number = models.CharField(max_length=20, validators=[phone_validator])
    address = models.CharField(max_length=255, blank=True)
    working_hours = models.CharField(max_length=120, blank=True)
    facebook_url = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Company information"
        verbose_name_plural = "Company information"

    def save(self, *args, **kwargs):
        # Enforce a single row so the API always returns one consistent record.
        self.pk = 1
        super().save(*args, **kwargs)

    def __str__(self):
        return self.company_name
