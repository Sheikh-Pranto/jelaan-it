import csv
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.views import LoginView, LogoutView, PasswordChangeView
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.analytics.labels import pretty
from apps.analytics.models import AnalyticsEvent, LiveVisitor
from apps.company.models import CompanyInfo
from apps.inquiries.models import Inquiry
from apps.services.models import Service

from .audit import record
from .forms import (
    CompanyForm, InquiryUpdateForm, ServiceForm, StaffAuthenticationForm,
    UserCreateForm, UserEditForm,
)
from .models import AuditLog
from .permissions import ADMIN, MANAGER, SUPPORT, current_role, get_role_level, role_required

User = get_user_model()


def _csv_safe(value):
    """Prefix risky leading characters to prevent spreadsheet formula injection."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@") else text


def _bars(values, labels, height=130):
    """Build SVG bar geometry (viewBox width 600) for a series of daily values."""
    step, peak = 600 / len(values), max(values) or 1
    bars = []
    for i, (count, label) in enumerate(zip(values, labels)):
        h = max(round(count / peak * height), 3)
        bars.append({"x": int(i * step) + 1, "y": 140 - h, "h": h, "w": max(int(step) - 2, 1),
                     "count": count, "label": label})
    return bars


def _with_pct(rows):
    """Add a 0-100 `pct` value relative to the largest row (used by progress bars)."""
    top = max((r["n"] for r in rows), default=0) or 1
    for row in rows:
        row["pct"] = round(row["n"] * 100 / top)
    return rows


def _live_visitors():
    return LiveVisitor.objects.filter(last_seen__gte=timezone.now() - timedelta(minutes=5))


def _form_page(request, form, title, back_url, submit_label="Save"):
    return render(request, "dashboard/form.html", {
        "form": form, "title": title, "back_url": back_url, "submit_label": submit_label,
    })


def _confirm_delete(request, label, cancel_url):
    return render(request, "dashboard/confirm_delete.html", {"label": label, "cancel_url": cancel_url})


# --- Authentication ------------------------------------------------------------
class DashboardLoginView(LoginView):
    template_name = "dashboard/login.html"
    authentication_form = StaffAuthenticationForm
    redirect_authenticated_user = True


class DashboardLogoutView(LogoutView):
    next_page = reverse_lazy("dashboard:login")


class DashboardPasswordChangeView(PasswordChangeView):
    template_name = "dashboard/form.html"
    success_url = reverse_lazy("dashboard:overview")
    extra_context = {"title": "Change password", "back_url": reverse_lazy("dashboard:overview"),
                     "submit_label": "Update password"}

    def form_valid(self, form):
        record(self.request, "auth.password_change", self.request.user.get_username())
        messages.success(self.request, "Your password has been updated.")
        return super().form_valid(form)


password_change = role_required(SUPPORT)(DashboardPasswordChangeView.as_view())


# --- Overview ------------------------------------------------------------------
@role_required(SUPPORT)
def overview(request):
    now, today = timezone.now(), timezone.localdate()
    qs = Inquiry.objects.all()
    total = qs.count()
    counts = {r["status"]: r["n"] for r in qs.order_by().values("status").annotate(n=Count("id"))}

    last30 = qs.filter(created_at__gte=now - timedelta(days=30)).count()
    prev30 = qs.filter(created_at__gte=now - timedelta(days=60), created_at__lt=now - timedelta(days=30)).count()
    change = round((last30 - prev30) * 100 / prev30) if prev30 else None

    # Daily series for the last 30 days, rendered as an SVG bar chart.
    daily = {
        r["d"]: r["n"]
        for r in qs.filter(created_at__date__gte=today - timedelta(days=29))
        .annotate(d=TruncDate("created_at")).order_by("d").values("d").annotate(n=Count("id"))
    }
    days = [today - timedelta(days=29 - i) for i in range(30)]
    bars = _bars([daily.get(d, 0) for d in days], [d.strftime("%d %b") for d in days])

    status_rows = [
        {"key": key, "label": label, "count": counts.get(key, 0),
         "pct": round(counts.get(key, 0) * 100 / total) if total else 0}
        for key, label in Inquiry.Status.choices
    ]
    top_services = list(
        Service.objects.annotate(n=Count("inquiries")).filter(n__gt=0).order_by("-n")[:5]
    )
    context = {
        "total": total, "new": counts.get("new", 0), "last30": last30, "change": change,
        "resolved_rate": round(counts.get("resolved", 0) * 100 / total) if total else 0,
        "today_count": qs.filter(created_at__date=today).count(),
        "bars": bars, "start_label": days[0].strftime("%d %b"), "end_label": days[-1].strftime("%d %b"),
        "status_rows": status_rows, "top_services": top_services,
        "top_max": top_services[0].n if top_services else 1,
        "recent": qs.select_related("service")[:6],
        "service_count": Service.objects.filter(is_active=True).count(),
        "live": _live_visitors().count(),
        "visitors_today": AnalyticsEvent.objects.filter(event_type="pageview", created_at__date=today)
        .values("visitor_id").distinct().count(),
    }
    return render(request, "dashboard/overview.html", context)


@role_required(SUPPORT)
def live_json(request):
    """Small JSON endpoint polled by the dashboard to refresh the live visitor count."""
    live = _live_visitors()
    pages = list(live.order_by().values("path").annotate(n=Count("visitor_id")).order_by("-n")[:5])
    return JsonResponse({"online": live.count(), "pages": pages})


@role_required(MANAGER)
def analytics(request):
    days = int(request.GET["days"]) if request.GET.get("days", "").isdigit() else 30
    days = days if days in (7, 30, 90) else 30
    today = timezone.localdate()
    start = today - timedelta(days=days - 1)
    events = AnalyticsEvent.objects.filter(created_at__date__gte=start)
    views = events.filter(event_type=AnalyticsEvent.Type.PAGEVIEW)

    daily = {
        r["d"]: r
        for r in views.annotate(d=TruncDate("created_at")).order_by("d").values("d")
        .annotate(v=Count("visitor_id", distinct=True), p=Count("id"))
    }
    day_list = [start + timedelta(days=i) for i in range(days)]
    visitors_series = [daily[d]["v"] if d in daily else 0 for d in day_list]
    views_series = [daily[d]["p"] if d in daily else 0 for d in day_list]
    labels = [d.strftime("%d %b") for d in day_list]
    total_visitors, total_views = sum(visitors_series), sum(views_series)

    def ranked(qs, field, blank=""):
        rows = list(qs.order_by().values(field).annotate(n=Count("id")).order_by("-n")[:8])
        for row in rows:
            row["name"] = row[field] or blank
        return _with_pct(rows)

    devices = ranked(views, "device", "Unknown")
    mobile = sum(r["n"] for r in devices if r["name"] == "mobile")

    service_rows = []
    since = Q(events__created_at__date__gte=start)
    for svc in Service.objects.annotate(
        v=Count("events", filter=since & Q(events__event_type="service_view"), distinct=True),
        r=Count("events", filter=since & Q(events__event_type="service_request"), distinct=True),
        leads=Count("inquiries", filter=Q(inquiries__created_at__date__gte=start), distinct=True),
    ).order_by("-v", "-r", "title"):
        service_rows.append({"service": svc, "views": svc.v, "requests": svc.r, "leads": svc.leads,
                             "rate": round(svc.leads * 100 / svc.v) if svc.v else None})

    clicks = [
        {"name": pretty(r["label"]), "n": r["n"]}
        for r in events.filter(event_type=AnalyticsEvent.Type.CLICK).exclude(label="").order_by()
        .values("label").annotate(n=Count("id")).order_by("-n")[:12]
    ]
    live = _live_visitors()
    context = {
        "days": days, "range_options": (7, 30, 90),
        "visitors_chart": _bars(visitors_series, labels), "start_label": labels[0], "end_label": labels[-1],
        "total_visitors": total_visitors, "total_views": total_views,
        "visitors_today": visitors_series[-1], "avg_pages": round(total_views / total_visitors, 1) if total_visitors else 0,
        "mobile_share": round(mobile * 100 / total_views) if total_views else 0,
        "live": live.count(),
        "live_pages": list(live.order_by().values("path").annotate(n=Count("visitor_id")).order_by("-n")[:5]),
        "top_pages": ranked(views, "path"),
        "sources": ranked(views, "referrer_host", "Direct / internal"),
        "devices": devices, "browsers": ranked(views, "browser", "Unknown"),
        "clicks": _with_pct(clicks), "service_rows": service_rows,
        "service_views": events.filter(event_type=AnalyticsEvent.Type.SERVICE_VIEW).count(),
        "service_requests": events.filter(event_type=AnalyticsEvent.Type.SERVICE_REQUEST).count(),
    }
    return render(request, "dashboard/analytics.html", context)


# --- Inquiries -----------------------------------------------------------------
def _filtered_inquiries(request):
    qs = Inquiry.objects.select_related("service")
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    service = request.GET.get("service", "")
    source = request.GET.get("source", "")
    if q:
        qs = qs.filter(Q(full_name__icontains=q) | Q(email__icontains=q) | Q(phone__icontains=q) | Q(message__icontains=q))
    if status in Inquiry.Status.values:
        qs = qs.filter(status=status)
    if service.isdigit():
        qs = qs.filter(service_id=int(service))
    if source in Inquiry.Source.values:
        qs = qs.filter(source=source)
    return qs, {"q": q, "status": status, "service": service, "source": source}


@role_required(SUPPORT)
def inquiries(request):
    if request.method == "POST":  # Bulk status change.
        action = request.POST.get("action", "")
        ids = [int(i) for i in request.POST.getlist("ids") if i.isdigit()]
        if action in Inquiry.Status.values and ids:
            updated = Inquiry.objects.filter(pk__in=ids).update(status=action)
            record(request, "inquiry.bulk_status", f"{updated} inquiries", f"set to {action}")
            messages.success(request, f"{updated} inquiries updated.")
        return redirect(request.get_full_path())

    qs, filters = _filtered_inquiries(request)

    if request.GET.get("export") == "csv":
        if get_role_level(request.user) < MANAGER:
            raise PermissionDenied
        record(request, "inquiry.export", "CSV", f"{qs.count()} rows")
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="jelaan-inquiries.csv"'
        writer = csv.writer(response)
        writer.writerow(["Name", "Email", "Phone", "Service", "Source", "Message", "Status", "Created"])
        for i in qs:
            writer.writerow([_csv_safe(i.full_name), _csv_safe(i.email), _csv_safe(i.phone),
                             _csv_safe(i.service), i.source, _csv_safe(i.message), i.status, i.created_at.isoformat()])
        return response

    page = Paginator(qs, 15).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)
    params.pop("export", None)
    return render(request, "dashboard/inquiry_list.html", {
        "page": page, "filters": filters, "querystring": params.urlencode(),
        "statuses": Inquiry.Status.choices, "sources": Inquiry.Source.choices, "services": Service.objects.all(),
    })


@role_required(SUPPORT)
def inquiry_detail(request, pk):
    inquiry = get_object_or_404(Inquiry.objects.select_related("service"), pk=pk)
    old_status = inquiry.status
    form = InquiryUpdateForm(request.POST or None, instance=inquiry)
    if request.method == "POST" and form.is_valid():
        form.save()
        record(request, "inquiry.update", f"Inquiry #{inquiry.pk}", f"status {old_status} -> {inquiry.status}")
        messages.success(request, "Inquiry updated.")
        return redirect("dashboard:inquiry_detail", pk=pk)
    return render(request, "dashboard/inquiry_detail.html", {"inquiry": inquiry, "form": form})


@role_required(MANAGER)
def inquiry_delete(request, pk):
    inquiry = get_object_or_404(Inquiry, pk=pk)
    if request.method == "POST":
        record(request, "inquiry.delete", f"Inquiry #{inquiry.pk}", inquiry.full_name)
        inquiry.delete()
        messages.success(request, "Inquiry deleted.")
        return redirect("dashboard:inquiries")
    return _confirm_delete(request, f"inquiry from {inquiry.full_name}", reverse("dashboard:inquiry_detail", args=[pk]))


# --- Services ------------------------------------------------------------------
@role_required(MANAGER)
def services(request):
    since = Q(events__created_at__date__gte=timezone.localdate() - timedelta(days=29))
    rows = Service.objects.annotate(
        views=Count("events", filter=since & Q(events__event_type="service_view"), distinct=True),
        requests=Count("events", filter=since & Q(events__event_type="service_request"), distinct=True),
        n=Count("inquiries", distinct=True),
    )
    return render(request, "dashboard/services.html", {"services": rows})


@role_required(MANAGER)
@require_POST
def service_toggle(request, pk):
    service = get_object_or_404(Service, pk=pk)
    service.is_active = not service.is_active
    service.save(update_fields=["is_active", "updated_at"])
    record(request, "service.toggle", service.title, "active" if service.is_active else "hidden")
    messages.success(request, f"\"{service.title}\" is now {'visible' if service.is_active else 'hidden'} on the website.")
    return redirect("dashboard:services")


@role_required(MANAGER)
def service_create(request):
    form = ServiceForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        service = form.save()
        record(request, "service.create", service.title)
        messages.success(request, "Service created.")
        return redirect("dashboard:services")
    return _form_page(request, form, "Add service", reverse("dashboard:services"), "Create service")


@role_required(MANAGER)
def service_edit(request, pk):
    service = get_object_or_404(Service, pk=pk)
    form = ServiceForm(request.POST or None, instance=service)
    if request.method == "POST" and form.is_valid():
        form.save()
        record(request, "service.update", service.title)
        messages.success(request, "Service updated.")
        return redirect("dashboard:services")
    return _form_page(request, form, f"Edit: {service.title}", reverse("dashboard:services"))


@role_required(MANAGER)
def service_delete(request, pk):
    service = get_object_or_404(Service, pk=pk)
    if request.method == "POST":
        record(request, "service.delete", service.title)
        service.delete()
        messages.success(request, "Service deleted.")
        return redirect("dashboard:services")
    return _confirm_delete(request, f"service \"{service.title}\"", reverse("dashboard:services"))


# --- Company settings ----------------------------------------------------------
@role_required(MANAGER)
def company(request):
    form = CompanyForm(request.POST or None, instance=CompanyInfo.objects.first() or CompanyInfo())
    if request.method == "POST" and form.is_valid():
        form.save()
        record(request, "company.update", "Company information")
        messages.success(request, "Company information saved.")
        return redirect("dashboard:company")
    return _form_page(request, form, "Company information", reverse("dashboard:overview"))


# --- Team management -----------------------------------------------------------
@role_required(ADMIN)
def users(request):
    rows = [(u, current_role(u)) for u in User.objects.filter(is_staff=True).order_by("username")]
    return render(request, "dashboard/users.html", {"rows": rows})


@role_required(ADMIN)
def user_create(request):
    form = UserCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        record(request, "user.create", user.get_username(), f"role {form.cleaned_data['role']}")
        messages.success(request, "Team member created.")
        return redirect("dashboard:users")
    return _form_page(request, form, "Add team member", reverse("dashboard:users"), "Create account")


@role_required(ADMIN)
def user_edit(request, pk):
    target = get_object_or_404(User, pk=pk, is_staff=True)
    form = UserEditForm(request.POST or None, instance=target, self_edit=target.pk == request.user.pk)
    if request.method == "POST" and form.is_valid():
        form.save()
        record(request, "user.update", target.get_username(), f"role {form.cleaned_data['role']}")
        messages.success(request, "Team member updated.")
        return redirect("dashboard:users")
    return _form_page(request, form, f"Edit: {target.get_username()}", reverse("dashboard:users"))


@role_required(ADMIN)
def audit(request):
    qs = AuditLog.objects.all()
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(username__icontains=q) | Q(action__icontains=q) | Q(target__icontains=q))
    page = Paginator(qs, 25).get_page(request.GET.get("page"))
    return render(request, "dashboard/audit.html", {"page": page, "q": q})
