"""projects/views.py"""
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView
from django.urls import reverse_lazy

from .models import Project, Material, ProjectMaterial
from .forms import ProjectForm, ProjectMaterialFormSet, MaterialForm, ProjectMaterialAddForm
from django.shortcuts import get_object_or_404, redirect


class MaterialCreateView(LoginRequiredMixin, CreateView):
    model = Material
    form_class = MaterialForm
    template_name = "projects/material_form.html"
    success_url = reverse_lazy("project-list")

    def get_success_url(self):
        next_url = self.request.GET.get("next")
        if next_url:
            return next_url
        return reverse_lazy("project-list")


class ProjectMaterialAddView(LoginRequiredMixin, CreateView):
    model = ProjectMaterial
    form_class = ProjectMaterialAddForm
    template_name = "projects/project_material_add.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["project"] = get_object_or_404(Project, pk=self.kwargs["pk"])
        return ctx

    def form_valid(self, form):
        project = get_object_or_404(Project, pk=self.kwargs["pk"])
        form.instance.project = project
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy("project-detail", kwargs={"pk": self.kwargs["pk"]})


class ProjectListView(LoginRequiredMixin, ListView):
    model = Project
    template_name = "projects/list.html"
    context_object_name = "projects"
    ordering = ["-start_date"]


class ProjectDetailView(LoginRequiredMixin, DetailView):
    model = Project
    template_name = "projects/detail.html"
    context_object_name = "project"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["materials"] = self.object.materials.select_related("material")
        from apps.procurement.models import Purchase
        from django.db.models import Sum
        spend_rows = Purchase.objects.filter(project=self.object).values("quantity", "unit_price")
        ctx["actual_spend"] = sum(r["quantity"] * r["unit_price"] for r in spend_rows)
        return ctx


class ProjectCreateView(LoginRequiredMixin, CreateView):
    model = Project
    form_class = ProjectForm
    template_name = "projects/form.html"
    success_url = reverse_lazy("project-list")

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        return super().form_valid(form)


class ProjectUpdateView(LoginRequiredMixin, UpdateView):
    model = Project
    form_class = ProjectForm
    template_name = "projects/form.html"
    success_url = reverse_lazy("project-list")
