from django.urls import path

from .views import TrackView

urlpatterns = [path("", TrackView.as_view(), name="track")]
