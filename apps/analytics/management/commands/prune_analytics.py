from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.analytics.models import AnalyticsEvent, LiveVisitor


class Command(BaseCommand):
    help = "Delete analytics events older than the given number of days (default 180)."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=180)

    def handle(self, *args, **options):
        cutoff = timezone.now() - timedelta(days=options["days"])
        deleted, _ = AnalyticsEvent.objects.filter(created_at__lt=cutoff).delete()
        LiveVisitor.objects.filter(last_seen__lt=timezone.now() - timedelta(hours=1)).delete()
        self.stdout.write(f"Removed {deleted} old analytics rows.")
