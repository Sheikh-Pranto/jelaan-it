import hashlib
import random
from datetime import timedelta
from urllib.parse import urlparse

from django.conf import settings
from django.utils import timezone

from .models import AnalyticsEvent, LiveVisitor

BOT_WORDS = ("bot", "crawl", "spider", "slurp", "headless", "curl", "wget", "python-requests",
             "monitor", "preview", "facebookexternalhit", "lighthouse")


def parse_user_agent(ua):
    """Return (is_bot, device, browser) using lightweight keyword checks."""
    low = (ua or "").lower()
    is_bot = not low or any(word in low for word in BOT_WORDS)
    if "ipad" in low or "tablet" in low or ("android" in low and "mobi" not in low):
        device = "tablet"
    elif "mobi" in low or "iphone" in low:
        device = "mobile"
    else:
        device = "desktop"
    if "edg/" in low:
        browser = "Edge"
    elif "opr/" in low or "opera" in low:
        browser = "Opera"
    elif "chrome" in low or "crios" in low:
        browser = "Chrome"
    elif "firefox" in low or "fxios" in low:
        browser = "Firefox"
    elif "safari" in low:
        browser = "Safari"
    else:
        browser = "Other"
    return is_bot, device, browser


def client_ip(request):
    return request.META.get("REMOTE_ADDR", "")


def visitor_hash(request):
    """Daily rotating, salted hash so visitors are counted without being identifiable."""
    raw = f"{settings.SECRET_KEY}|{timezone.localdate()}|{client_ip(request)}|{request.META.get('HTTP_USER_AGENT', '')}"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


def should_track(request):
    """Skip bots, staff members and visitors who send Do Not Track."""
    if request.META.get("HTTP_DNT") == "1":
        return False
    user = getattr(request, "user", None)
    if user is not None and getattr(user, "is_staff", False):
        return False
    return not parse_user_agent(request.META.get("HTTP_USER_AGENT", ""))[0]


def external_referrer(request):
    host = urlparse(request.META.get("HTTP_REFERER", "")).hostname or ""
    own = request.get_host().split(":")[0]
    return "" if host == own else host[:120]


def touch_live(visitor_id, path):
    """Mark the visitor as active now and occasionally remove stale rows."""
    now = timezone.now()
    LiveVisitor.objects.update_or_create(visitor_id=visitor_id, defaults={"path": path[:200], "last_seen": now})
    if random.random() < 0.02:
        LiveVisitor.objects.filter(last_seen__lt=now - timedelta(hours=1)).delete()


def record_event(request, event_type, path="", label="", service=None, with_referrer=False):
    _, device, browser = parse_user_agent(request.META.get("HTTP_USER_AGENT", ""))
    vid = visitor_hash(request)
    AnalyticsEvent.objects.create(
        event_type=event_type, visitor_id=vid, path=path[:200], label=label, service=service,
        referrer_host=external_referrer(request) if with_referrer else "", device=device, browser=browser,
    )
    touch_live(vid, path)


def track_pageview(request):
    if should_track(request):
        record_event(request, AnalyticsEvent.Type.PAGEVIEW, path=request.path, with_referrer=True)
