"""accounts/forms.py"""
from django import forms
from .models import UserProfile


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ("phone",)
        widgets = {
            "phone": forms.TextInput(attrs={"class": "form-input", "placeholder": "+92-300-0000000"}),
        }
