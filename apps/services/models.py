from django.db import models


class Service(models.Model):
    """A service offered by the company and displayed on the public website."""

    title = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    short_description = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    features = models.TextField(
        blank=True, help_text="Key features or deliverables, one per line. Shown in the service details."
    )
    is_featured = models.BooleanField(default=False, help_text="Highlight this service on the website.")
    icon = models.CharField(
        max_length=50, blank=True, help_text="Icon name or emoji used by the frontend."
    )
    display_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order", "title"]

    def __str__(self):
        return self.title

    @property
    def feature_list(self):
        """Non-empty feature lines, used by templates."""
        return [line.strip() for line in self.features.splitlines() if line.strip()]
