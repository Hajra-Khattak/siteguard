"""suppliers/forms.py"""
from django import forms
from .models import Supplier


class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ("name", "contact_name", "phone", "email", "address", "is_active")
        widgets = {
            "name":         forms.TextInput(attrs={"class": "form-input"}),
            "contact_name": forms.TextInput(attrs={"class": "form-input"}),
            "phone":        forms.TextInput(attrs={"class": "form-input"}),
            "email":        forms.EmailInput(attrs={"class": "form-input"}),
            "address":      forms.Textarea(attrs={"class": "form-input", "rows": 2}),
        }
