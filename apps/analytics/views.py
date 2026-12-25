from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .serializers import TrackSerializer
from .utils import record_event, should_track, touch_live, visitor_hash


class TrackView(APIView):
    """Receives click, service and heartbeat events from the public website."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "track"

    def post(self, request):
        django_request = request._request  # Plain request: has the session user and headers.
        serializer = TrackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if should_track(django_request):
            if data["event_type"] == "ping":
                touch_live(visitor_hash(django_request), data["path"])
            else:
                record_event(django_request, data["event_type"], path=data["path"],
                             label=data["label"], service=data["service"])
        return Response(status=204)
