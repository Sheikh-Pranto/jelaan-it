from rest_framework import serializers

from .models import Service


class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = ("id", "title", "slug", "short_description", "description", "features", "icon")
        read_only_fields = fields
