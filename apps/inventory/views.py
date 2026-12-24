"""inventory/views.py – Fast entry forms for storekeepers."""
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import CreateView, ListView
from django.urls import reverse_lazy

from .models import Issue, StockCount
from .forms import IssueForm, StockCountForm


class IssueCreateView(LoginRequiredMixin, CreateView):
    model = Issue
    form_class = IssueForm
    template_name = "inventory/issue_form.html"
    success_url = reverse_lazy("issue-create")  # loop back for fast entry

    def form_valid(self, form):
        form.instance.issued_by = self.request.user
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["recent"] = Issue.objects.select_related("material", "project").order_by("-created_at")[:5]
        return ctx


class StockCountCreateView(LoginRequiredMixin, CreateView):
    model = StockCount
    form_class = StockCountForm
    template_name = "inventory/stockcount_form.html"
    success_url = reverse_lazy("stockcount-create")

    def form_valid(self, form):
        form.instance.counted_by = self.request.user
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["recent"] = StockCount.objects.select_related("material", "project").order_by("-created_at")[:5]
        
        # Calculate Expected Stock for each material in each project:
        # Expected = Delivered - Issued
        from apps.projects.models import Project, ProjectMaterial
        from apps.procurement.models import Delivery
        from django.db.models import Sum

        expected_map = {}
        for pm in ProjectMaterial.objects.select_related("project", "material"):
            proj_id = pm.project_id
            mat_id = pm.material_id
            key = f"{proj_id}_{mat_id}"
            
            deliv_agg = Delivery.objects.filter(
                purchase__project_id=proj_id,
                purchase__material_id=mat_id
            ).aggregate(
                rec=Sum("quantity_received"),
                defec=Sum("defective_quantity")
            )
            rec = deliv_agg["rec"] or 0
            defec = deliv_agg["defec"] or 0
            delivered = rec - defec
            
            iss_agg = Issue.objects.filter(
                project_id=proj_id,
                material_id=mat_id
            ).aggregate(total=Sum("quantity"))
            issued = iss_agg["total"] or 0
            
            expected = delivered - issued
            expected_map[key] = {
                "project_name": pm.project.name,
                "material_name": pm.material.name,
                "unit": pm.material.unit,
                "delivered": float(delivered),
                "issued": float(issued),
                "expected": float(expected),
            }
        ctx["expected_map_json"] = expected_map
        return ctx


class IssueListView(LoginRequiredMixin, ListView):
    model = Issue
    template_name = "inventory/issue_list.html"
    context_object_name = "issues"
    ordering = ["-date", "-created_at"]
    paginate_by = 30
