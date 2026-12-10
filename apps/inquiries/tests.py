from django.core.cache import cache
from django.urls import reverse
from rest_framework.test import APITestCase

from .models import Inquiry


class InquiryApiTests(APITestCase):
    def setUp(self):
        cache.clear()  # Reset throttle counters between tests.
        self.url = reverse("inquiry-create")

    def payload(self, **overrides):
        data = {
            "full_name": "Test User",
            "email": "test@example.com",
            "phone": "+8801700000000",
            "message": "I would like a quote for a website.",
        }
        data.update(overrides)
        return data

    def test_valid_inquiry_is_saved(self):
        response = self.client.post(self.url, self.payload(), format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Inquiry.objects.count(), 1)

    def test_honeypot_submission_is_not_saved(self):
        response = self.client.post(self.url, self.payload(website="spam.com"), format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Inquiry.objects.count(), 0)

    def test_invalid_phone_is_rejected(self):
        response = self.client.post(self.url, self.payload(phone="abc"), format="json")
        self.assertEqual(response.status_code, 400)

    def test_html_is_stripped_from_message(self):
        self.client.post(
            self.url, self.payload(message="<script>alert(1)</script>Need a mobile app"), format="json"
        )
        self.assertNotIn("<script>", Inquiry.objects.get().message)
