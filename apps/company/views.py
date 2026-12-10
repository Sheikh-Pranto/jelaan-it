from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import CompanyInfo
from .serializers import CompanyInfoSerializer


class CompanyInfoView(APIView):
    """Public contact information shown on the website."""

    permission_classes = [AllowAny]

    def get(self, request):
        info = CompanyInfo.objects.first()
        if info is None:
            return Response({"detail": "Company information is not configured."}, status=404)
        return Response(CompanyInfoSerializer(info).data)
