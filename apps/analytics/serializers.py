from rest_framework import serializers

from apps.services.models import Service


class TrackSerializer(serializers.Serializer):
    """Strictly validated payload for browser tracking events."""

    event_type = serializers.ChoiceField(choices=["click", "service_view", "service_request", "ping"])
    label = serializers.RegexField(r"^[a-z0-9_-]{0,60}$", required=False, allow_blank=True, default="")
    service = serializers.PrimaryKeyRelatedField(
        queryset=Service.objects.filter(is_active=True), required=False, allow_null=True, default=None
    )
    path = serializers.CharField(max_length=200, required=False, allow_blank=True, default="/")

    def validate_path(self, value):
        value = value.split("?")[0].split("#")[0]
        return value if value.startswith("/") else "/"
