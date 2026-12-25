from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from apps.inquiries.models import Inquiry
from apps.services.models import Service

from .models import AnalyticsEvent, LiveVisitor

BROWSER = {"HTTP_USER_AGENT": "Mozilla/5.0 (Windows NT 10.0) AppleWebKit/537.36 Chrome/120.0 Safari/537.36"}
PHONE = {"HTTP_USER_AGENT": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0) AppleWebKit/605.1.15 Mobile Safari/604.1"}


class TrackingTests(TestCase):
    def setUp(self):
        cache.clear()
        self.service = Service.objects.create(title="Web", slug="web", short_description="Websites")
        self.url = reverse("track")

    def test_pageview_recorded_for_real_browser_only(self):
        self.client.get("/", **BROWSER)
        self.client.get("/", HTTP_USER_AGENT="Googlebot/2.1")
        self.assertEqual(AnalyticsEvent.objects.filter(event_type="pageview").count(), 1)
        self.assertEqual(LiveVisitor.objects.count(), 1)

    def test_do_not_track_is_respected(self):
        self.client.get("/", HTTP_DNT="1", **BROWSER)
        self.assertEqual(AnalyticsEvent.objects.count(), 0)

    def test_device_and_referrer_are_parsed(self):
        self.client.get("/", HTTP_REFERER="https://www.google.com/search?q=x", **PHONE)
        event = AnalyticsEvent.objects.get()
        self.assertEqual((event.device, event.referrer_host), ("mobile", "www.google.com"))

    def test_click_and_service_events(self):
        payload = {"event_type": "service_view", "service": self.service.pk, "path": "/"}
        self.assertEqual(self.client.post(self.url, payload, content_type="application/json", **BROWSER).status_code, 204)
        self.client.post(self.url, {"event_type": "click", "label": "whatsapp_float"}, content_type="application/json", **BROWSER)
        self.assertEqual(AnalyticsEvent.objects.filter(service=self.service).count(), 1)
        self.assertTrue(AnalyticsEvent.objects.filter(label="whatsapp_float").exists())

    def test_invalid_payload_is_rejected(self):
        for bad in ({"event_type": "hack"}, {"event_type": "click", "label": "<script>"}):
            response = self.client.post(self.url, bad, content_type="application/json", **BROWSER)
            self.assertEqual(response.status_code, 400)

    def test_ping_updates_live_only(self):
        self.client.post(self.url, {"event_type": "ping"}, content_type="application/json", **BROWSER)
        self.assertEqual(AnalyticsEvent.objects.count(), 0)
        self.assertEqual(LiveVisitor.objects.count(), 1)

    def test_service_request_inquiry_keeps_source(self):
        response = self.client.post(reverse("inquiry-create"), {
            "full_name": "Rina Akter", "email": "r@x.com", "phone": "01711111111", "service": self.service.pk,
            "message": "I am interested in Web.", "source": "service_request"}, content_type="application/json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Inquiry.objects.get().source, "service_request")


class AnalyticsDashboardTests(TestCase):
    def test_analytics_page_and_live_endpoint(self):
        User = get_user_model()
        admin = User.objects.create_superuser("boss", "b@x.com", "Str0ng-Pass-123!")
        service = Service.objects.create(title="Web", slug="web", short_description="x")
        self.client.get("/", **BROWSER)
        self.client.post(reverse("track"), {"event_type": "click", "label": "hero_explore"}, content_type="application/json", **BROWSER)
        self.client.post(reverse("track"), {"event_type": "service_view", "service": service.pk}, content_type="application/json", **BROWSER)
        self.client.force_login(admin)
        for days in (7, 30, 90):
            page = self.client.get(reverse("dashboard:analytics") + f"?days={days}")
            self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Hero: Explore Services")
        live = self.client.get(reverse("dashboard:live")).json()
        self.assertEqual(live["online"], 1)
        self.assertEqual(self.client.post(reverse("dashboard:service_toggle", args=[service.pk])).status_code, 302)
        service.refresh_from_db()
        self.assertFalse(service.is_active)
        self.assertEqual(self.client.get(reverse("dashboard:services")).status_code, 200)
