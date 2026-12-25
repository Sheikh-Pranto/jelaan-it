from django.apps import AppConfig
from django.db.models.signals import post_migrate


def create_roles(sender, **kwargs):
    """Ensure the role groups exist after migrations."""
    from django.contrib.auth.models import Group

    for name in ("Support", "Manager"):
        Group.objects.get_or_create(name=name)


class DashboardConfig(AppConfig):
    name = "apps.dashboard"
    verbose_name = "Admin dashboard"

    def ready(self):
        from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed

        from .audit import record

        post_migrate.connect(create_roles, sender=self)

        def on_login(sender, request, user, **kwargs):
            record(request, "auth.login", user.get_username(), user=user)

        def on_logout(sender, request, user, **kwargs):
            if user:
                record(request, "auth.logout", user.get_username(), user=user)

        def on_failed(sender, credentials, request=None, **kwargs):
            record(request, "auth.login_failed", credentials.get("username", ""))

        user_logged_in.connect(on_login, weak=False)
        user_logged_out.connect(on_logout, weak=False)
        user_login_failed.connect(on_failed, weak=False)
