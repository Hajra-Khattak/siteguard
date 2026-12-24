"""inventory/forms.py – Mobile-friendly forms optimised for fast entry."""
from django import forms
from .models import Issue, StockCount


class IssueForm(forms.ModelForm):
    class Meta:
        model = Issue
        fields = ("project", "material", "quantity", "issued_to", "area", "date", "notes")
        widgets = {
            "project":   forms.Select(attrs={"class": "form-input"}),
            "material":  forms.Select(attrs={"class": "form-input"}),
            "quantity":  forms.NumberInput(attrs={"class": "form-input mono", "step": "0.001", "inputmode": "decimal"}),
            "issued_to": forms.TextInput(attrs={"class": "form-input", "placeholder": "Name / team"}),
            "area":      forms.TextInput(attrs={"class": "form-input", "placeholder": "Site zone / section"}),
            "date":      forms.DateInput(attrs={"class": "form-input", "type": "date"}),
            "notes":     forms.Textarea(attrs={"class": "form-input", "rows": 2}),
        }


class StockCountForm(forms.ModelForm):
    class Meta:
        model = StockCount
        fields = ("project", "material", "physical_quantity", "date", "notes")
        widgets = {
            "project":          forms.Select(attrs={"class": "form-input"}),
            "material":         forms.Select(attrs={"class": "form-input"}),
            "physical_quantity": forms.NumberInput(attrs={"class": "form-input mono", "step": "0.001", "inputmode": "decimal"}),
            "date":             forms.DateInput(attrs={"class": "form-input", "type": "date"}),
            "notes":            forms.Textarea(attrs={"class": "form-input", "rows": 2}),
        }
