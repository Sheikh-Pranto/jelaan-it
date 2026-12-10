from django.contrib import admin

from .models import CompanyInfo


@admin.register(CompanyInfo)
class CompanyInfoAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        # Only one record may exist.
        return not CompanyInfo.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
