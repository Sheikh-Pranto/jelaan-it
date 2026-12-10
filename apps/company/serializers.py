from rest_framework import serializers

from .models import CompanyInfo


class CompanyInfoSerializer(serializers.ModelSerializer):
    class Meta:
        model = CompanyInfo
        exclude = ("id", "updated_at")
        read_only_fields = [f.name for f in CompanyInfo._meta.fields]
