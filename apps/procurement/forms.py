"""procurement/forms.py"""
from django import forms
from .models import Purchase, Delivery


class PurchaseForm(forms.ModelForm):
    class Meta:
        model = Purchase
        fields = ("project", "supplier", "material", "quantity", "unit_price", "date", "reference", "notes")
        widgets = {
            "project":    forms.Select(attrs={"class": "form-input", "id": "id_purchase_project"}),
            "supplier":   forms.Select(attrs={"class": "form-input"}),
            "material":   forms.Select(attrs={"class": "form-input", "id": "id_purchase_material"}),
            "quantity":   forms.NumberInput(attrs={"class": "form-input mono", "step": "0.001"}),
            "unit_price": forms.NumberInput(attrs={"class": "form-input mono", "step": "0.01"}),
            "date":       forms.DateInput(attrs={"class": "form-input", "type": "date"}),
            "reference":  forms.TextInput(attrs={"class": "form-input", "placeholder": "PO / Invoice #"}),
            "notes":      forms.Textarea(attrs={"class": "form-input", "rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # If project is passed in initial or submitted in data, filter materials to only planned materials for this project
        project_id = None
        if self.is_bound:
            project_id = self.data.get("project")
        else:
            project_id = self.initial.get("project")

        if project_id:
            from apps.projects.models import ProjectMaterial, Material
            planned_mat_ids = ProjectMaterial.objects.filter(project_id=project_id).values_list("material_id", flat=True)
            if planned_mat_ids.exists():
                self.fields["material"].queryset = Material.objects.filter(id__in=planned_mat_ids)
            else:
                self.fields["material"].empty_label = "No planned materials found for this project"


class DeliveryForm(forms.ModelForm):
    class Meta:
        model = Delivery
        fields = ("purchase", "quantity_received", "defective_quantity", "date", "notes")
        widgets = {
            "purchase":          forms.Select(attrs={"class": "form-input", "id": "id_purchase_select"}),
            "quantity_received":  forms.NumberInput(attrs={"class": "form-input mono", "step": "0.001"}),
            "defective_quantity": forms.NumberInput(attrs={"class": "form-input mono", "step": "0.001"}),
            "date":              forms.DateInput(attrs={"class": "form-input", "type": "date"}),
            "notes":             forms.Textarea(attrs={"class": "form-input", "rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filter purchases to only those that still have remaining balance (shortfall > 0)
        # or if an initial purchase was specified
        initial_po = kwargs.get("initial", {}).get("purchase")
        all_pos = Purchase.objects.select_related("project", "supplier", "material").prefetch_related("deliveries").all()
        open_po_ids = [
            p.pk for p in all_pos
            if p.shortfall > 0 or (initial_po and (p == initial_po or p.pk == getattr(initial_po, 'pk', initial_po)))
        ]
        self.fields["purchase"].queryset = Purchase.objects.filter(id__in=open_po_ids).select_related("project", "supplier", "material")
        if not open_po_ids:
            self.fields["purchase"].empty_label = "No pending Purchase Orders (All POs fully delivered!)"

    def clean(self):
        cleaned_data = super().clean()
        purchase = cleaned_data.get("purchase")
        received = cleaned_data.get("quantity_received") or 0
        defective = cleaned_data.get("defective_quantity") or 0

        if purchase:
            accepted = received - defective
            remaining = purchase.shortfall
            if remaining <= 0:
                raise forms.ValidationError(
                    f"PO #{purchase.pk} is already fully delivered! Total ordered: {purchase.quantity}, Delivered: {purchase.total_delivered}."
                )
            if accepted > remaining:
                raise forms.ValidationError(
                    f"Cannot deliver more than remaining quantity on PO #{purchase.pk}. "
                    f"Remaining shortfall is {remaining} {purchase.material.unit}, but you entered net accepted {accepted} {purchase.material.unit}."
                )
        return cleaned_data
