from django import forms
from django.contrib.auth import get_user_model, password_validation
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.utils.text import slugify

from apps.company.models import CompanyInfo
from apps.inquiries.models import Inquiry
from apps.services.models import Service

from .permissions import ROLE_CHOICES, apply_role, current_role

User = get_user_model()


class StaffAuthenticationForm(AuthenticationForm):
    """Login form that only admits active staff accounts."""

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_staff:
            raise forms.ValidationError("This account does not have dashboard access.", code="no_access")


class InquiryUpdateForm(forms.ModelForm):
    class Meta:
        model = Inquiry
        fields = ("status", "internal_notes")
        widgets = {"internal_notes": forms.Textarea(attrs={"rows": 5})}


class ServiceForm(forms.ModelForm):
    slug = forms.SlugField(required=False, max_length=140, help_text="Leave empty to generate from the title.")

    icon = forms.CharField(required=False, max_length=50, help_text="An emoji shown on the website, for example 🌐 📱 🔒 ☁️ 🛠️")

    class Meta:
        model = Service
        fields = ("title", "slug", "short_description", "description", "features", "icon",
                  "display_order", "is_featured", "is_active")
        widgets = {
            "description": forms.Textarea(attrs={"rows": 5}),
            "features": forms.Textarea(attrs={"rows": 5, "placeholder": "Responsive design\nSecure admin panel\nSEO ready"}),
        }

    def clean(self):
        data = super().clean()
        title, slug = data.get("title"), data.get("slug")
        if title and not slug:
            base = slugify(title)[:130] or "service"
            candidate, n = base, 2
            others = Service.objects.exclude(pk=self.instance.pk)
            while others.filter(slug=candidate).exists():
                candidate, n = f"{base}-{n}", n + 1
            data["slug"] = candidate
        return data


class CompanyForm(forms.ModelForm):
    class Meta:
        model = CompanyInfo
        exclude = ("updated_at",)


class UserCreateForm(UserCreationForm):
    role = forms.ChoiceField(choices=ROLE_CHOICES, initial="support")

    class Meta(UserCreationForm.Meta):
        fields = ("username", "first_name", "last_name", "email")

    def save(self, commit=True):
        user = super().save(commit=False)
        role = self.cleaned_data["role"]
        user.is_staff = True
        user.is_superuser = role == "administrator"
        user.save()
        apply_role(user, role)
        return user


class UserEditForm(forms.ModelForm):
    role = forms.ChoiceField(choices=ROLE_CHOICES)
    new_password = forms.CharField(
        required=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text="Leave empty to keep the current password.",
    )

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "is_active")

    def __init__(self, *args, self_edit=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["role"].initial = current_role(self.instance)
        if self_edit:  # Nobody can change their own role or deactivate themselves.
            self.fields["role"].disabled = True
            self.fields["is_active"].disabled = True

    def clean_new_password(self):
        password = self.cleaned_data["new_password"]
        if password:
            password_validation.validate_password(password, self.instance)
        return password

    def save(self, commit=True):
        user = super().save(commit=False)
        role = self.cleaned_data["role"]
        user.is_staff = True
        user.is_superuser = role == "administrator"
        if self.cleaned_data["new_password"]:
            user.set_password(self.cleaned_data["new_password"])
        user.save()
        apply_role(user, role)
        return user
