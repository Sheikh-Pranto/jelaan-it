from django.utils.html import strip_tags
from rest_framework import serializers

from apps.company.models import phone_validator
from apps.services.models import Service

from .models import Inquiry


class InquiryCreateSerializer(serializers.ModelSerializer):
    """Validates and sanitises public inquiry submissions."""

    phone = serializers.CharField(max_length=20, validators=[phone_validator])
    service = serializers.PrimaryKeyRelatedField(
        queryset=Service.objects.filter(is_active=True), required=False, allow_null=True
    )
    # Honeypot field: hidden from humans in the form, bots tend to fill it in.
    website = serializers.CharField(required=False, allow_blank=True, write_only=True)

    class Meta:
        model = Inquiry
        fields = ("full_name", "email", "phone", "service", "message", "source", "website")

    @staticmethod
    def _clean_text(value):
        # Strip any HTML so stored content can never carry markup or scripts.
        return strip_tags(value).strip()

    def validate_full_name(self, value):
        value = self._clean_text(value)
        if len(value) < 2:
            raise serializers.ValidationError("Please enter your full name.")
        return value

    def validate_message(self, value):
        value = self._clean_text(value)
        if len(value) < 10:
            raise serializers.ValidationError("Message must be at least 10 characters.")
        return value
