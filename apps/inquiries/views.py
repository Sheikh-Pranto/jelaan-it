from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import BaseThrottle, ScopedRateThrottle
from rest_framework.views import APIView

from .serializers import InquiryCreateSerializer

SUCCESS_MESSAGE = {"detail": "Thank you! Our team will contact you soon."}


class InquiryCreateView(APIView):
    """Public endpoint that stores a visitor inquiry (write-only, rate limited)."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "inquiry"

    def post(self, request):
        serializer = InquiryCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)

        # Honeypot triggered: pretend success but store nothing.
        if data.pop("website", ""):
            return Response(SUCCESS_MESSAGE, status=status.HTTP_201_CREATED)

        serializer.save(
            ip_address=BaseThrottle().get_ident(request),
            user_agent=request.META.get("HTTP_USER_AGENT", "")[:255],
        )
        # Never echo stored data back to the client.
        return Response(SUCCESS_MESSAGE, status=status.HTTP_201_CREATED)
