"""projects/forms.py"""
from django import forms
from .models import Project, Material, ProjectMaterial


class MaterialForm(forms.ModelForm):
    class Meta:
        model = Material
        fields = ("name", "unit", "description")
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-input", "placeholder": "e.g. Portland Cement (50kg)"}),
            "unit": forms.TextInput(attrs={"class": "form-input", "placeholder": "e.g. bags, kg, m3, pcs"}),
            "description": forms.Textarea(attrs={"class": "form-input", "rows": 2}),
        }


class ProjectMaterialAddForm(forms.ModelForm):
    class Meta:
        model = ProjectMaterial
        fields = ("material", "planned_quantity", "planned_unit_rate")
        widgets = {
            "material": forms.Select(attrs={"class": "form-input"}),
            "planned_quantity": forms.NumberInput(attrs={"class": "form-input mono", "step": "0.001"}),
            "planned_unit_rate": forms.NumberInput(attrs={"class": "form-input mono", "step": "0.01"}),
        }


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ("name", "location", "start_date", "budget", "description", "is_active")
        widgets = {
            "name":        forms.TextInput(attrs={"class": "form-input"}),
            "location":    forms.TextInput(attrs={"class": "form-input"}),
            "start_date":  forms.DateInput(attrs={"class": "form-input", "type": "date"}),
            "budget":      forms.NumberInput(attrs={"class": "form-input"}),
            "description": forms.Textarea(attrs={"class": "form-input", "rows": 3}),
        }


ProjectMaterialFormSet = forms.inlineformset_factory(
    Project,
    ProjectMaterial,
    fields=("material", "planned_quantity", "planned_unit_rate"),
    extra=1,
    can_delete=True,
)
