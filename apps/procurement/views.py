"""procurement/views.py"""
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import CreateView, DetailView, TemplateView, ListView
from django.urls import reverse_lazy

from .models import Purchase, Delivery
from .forms import PurchaseForm, DeliveryForm
from apps.projects.models import Project, ProjectMaterial


class PurchaseListView(LoginRequiredMixin, ListView):
    model = Purchase
    template_name = "procurement/purchase_list.html"
    context_object_name = "purchases"
    ordering = ["-date", "-created_at"]
    paginate_by = 25

    def get_queryset(self):
        qs = Purchase.objects.select_related("project", "supplier", "material", "created_by").prefetch_related("deliveries")
        project_id = self.request.GET.get("project")
        supplier_id = self.request.GET.get("supplier")
        if project_id:
            qs = qs.filter(project_id=project_id)
        if supplier_id:
            qs = qs.filter(supplier_id=supplier_id)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["projects"] = Project.objects.filter(is_active=True)
        ctx["selected_project"] = self.request.GET.get("project", "")
        ctx["selected_status"] = self.request.GET.get("status", "")

        # Apply status filter post-queryset (shortfall is a property, not a DB field)
        status = self.request.GET.get("status", "")
        if status == "open":
            ctx["purchases"] = [p for p in ctx["purchases"] if p.shortfall > 0]
        elif status == "fulfilled":
            ctx["purchases"] = [p for p in ctx["purchases"] if p.shortfall <= 0]
        return ctx


class PurchaseCreateView(LoginRequiredMixin, CreateView):
    model = Purchase
    form_class = PurchaseForm
    template_name = "procurement/purchase_form.html"
    success_url = reverse_lazy("dashboard")

    def get_initial(self):
        initial = super().get_initial()
        proj_id = self.request.GET.get("project")
        if proj_id:
            initial["project"] = proj_id
        return initial

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        # Build mapping of project_id -> list of planned materials
        # {project_id: [{'id': m.id, 'name': m.name, 'unit': m.unit, 'planned_rate': float(pm.planned_unit_rate)}]}
        proj_mat_map = {}
        for pm in ProjectMaterial.objects.select_related("project", "material"):
            p_id = pm.project_id
            if p_id not in proj_mat_map:
                proj_mat_map[p_id] = []
            proj_mat_map[p_id].append({
                "id": pm.material.id,
                "name": pm.material.name,
                "unit": pm.material.unit,
                "rate": float(pm.planned_unit_rate),
            })
        ctx["project_materials_json"] = proj_mat_map
        return ctx

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy("purchase-detail", kwargs={"pk": self.object.pk})


class PurchaseDetailView(LoginRequiredMixin, DetailView):
    model = Purchase
    template_name = "procurement/purchase_detail.html"
    context_object_name = "purchase"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["deliveries"] = self.object.deliveries.all()
        ctx["delivery_form"] = DeliveryForm(initial={"purchase": self.object})
        return ctx


class DeliveryCreateView(LoginRequiredMixin, CreateView):
    model = Delivery
    form_class = DeliveryForm
    template_name = "procurement/delivery_form.html"
    success_url = reverse_lazy("dashboard")

    def get_initial(self):
        initial = super().get_initial()
        po_id = self.request.GET.get("purchase")
        if po_id:
            try:
                initial["purchase"] = Purchase.objects.get(pk=po_id)
            except Purchase.DoesNotExist:
                pass
        return initial

    def form_valid(self, form):
        form.instance.received_by = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy("purchase-detail", kwargs={"pk": self.object.purchase.pk})

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        # Previous deliveries log
        ctx["recent_deliveries"] = (
            Delivery.objects
            .select_related("purchase__project", "purchase__supplier", "purchase__material", "received_by")
            .order_by("-date", "-created_at")[:15]
        )

        # All open POs (shortfall > 0) for the table on the page
        all_pos = Purchase.objects.select_related("project", "supplier", "material").prefetch_related("deliveries")
        ctx["open_purchases"] = [p for p in all_pos if p.shortfall > 0]

        # Prepare JSON metadata for all open purchases so UI can show Ordered, Delivered, Remaining live
        po_meta = {}
        for p in all_pos:
            po_meta[p.pk] = {
                "project": p.project.name,
                "supplier": p.supplier.name,
                "material": p.material.name,
                "unit": p.material.unit,
                "ordered": float(p.quantity),
                "delivered": float(p.total_delivered),
                "remaining": float(p.shortfall),
                "unit_price": float(p.unit_price),
            }
        ctx["po_metadata_json"] = po_meta
        return ctx


class DeliveryVerificationView(LoginRequiredMixin, TemplateView):
    template_name = "procurement/verification.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        # Get all purchases with delivery shortfalls
        from apps.procurement.models import Purchase
        purchases = Purchase.objects.select_related(
            "project", "supplier", "material"
        ).prefetch_related("deliveries")

        flags = []
        for p in purchases:
            if p.total_delivered < p.quantity:
                shortfall_pct = float(p.shortfall / p.quantity * 100)
                flags.append({
                    "purchase": p,
                    "shortfall": p.shortfall,
                    "shortfall_pct": round(shortfall_pct, 1),
                })
        ctx["flags"] = sorted(flags, key=lambda x: -x["shortfall_pct"])
        return ctx
