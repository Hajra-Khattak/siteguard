"""reports/views.py"""
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404
from django.views.generic import TemplateView, View
from django.http import HttpResponse

from apps.projects.models import Project
from apps.suppliers.models import Supplier
from apps.procurement.models import Purchase
from .variance import compute_variance_report
from .leakage import leakage_summary
from .supplier_score import all_supplier_scores, compute_supplier_score
from .export import export_variance_excel, export_variance_pdf


class VarianceReportView(LoginRequiredMixin, TemplateView):
    template_name = "reports/variance.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        project = get_object_or_404(Project, pk=self.kwargs["project_pk"])
        rows = compute_variance_report(project)
        investigate = [r for r in rows if r["flag"] == "Investigate"]
        watch = [r for r in rows if r["flag"] == "Watch"]
        ok = [r for r in rows if r["flag"] == "OK"]
        
        # Recent purchase orders for this project
        recent_purchases = (
            Purchase.objects
            .filter(project=project)
            .select_related("material", "supplier", "created_by")
            .order_by("-date", "-created_at")
        )
        
        ctx.update({
            "project": project,
            "rows": rows,
            "investigate_count": len(investigate),
            "watch_count": len(watch),
            "ok_count": len(ok),
            "recent_purchases": recent_purchases,
        })
        return ctx


class LeakageHubView(LoginRequiredMixin, TemplateView):
    template_name = "reports/leakage_hub.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        projects = Project.objects.filter(is_active=True)
        reports = []
        for p in projects:
            summary = leakage_summary(p)
            spike_count = len(summary["price_spikes"])
            repeat_count = len(summary["repeat_purchases"])
            fast_count = len(summary["fast_consumption"])
            total_leakage_flags = spike_count + repeat_count + fast_count
            reports.append({
                "project": p,
                "spike_count": spike_count,
                "repeat_count": repeat_count,
                "fast_count": fast_count,
                "total_flags": total_leakage_flags,
                "summary": summary,
            })
        ctx["reports"] = reports
        return ctx


class LeakageView(LoginRequiredMixin, TemplateView):
    template_name = "reports/leakage.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        project = get_object_or_404(Project, pk=self.kwargs["project_pk"])
        ctx["project"] = project
        ctx.update(leakage_summary(project))
        return ctx


class SupplierPerformanceView(LoginRequiredMixin, TemplateView):
    template_name = "reports/supplier_performance.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["scores"] = all_supplier_scores()
        return ctx


class ExportExcelView(LoginRequiredMixin, View):
    def get(self, request, report_type, project_pk):
        project = get_object_or_404(Project, pk=project_pk)
        wb = export_variance_excel(project)
        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = f'attachment; filename="variance_{project_pk}.xlsx"'
        wb.save(response)
        return response


class ExportPdfView(LoginRequiredMixin, View):
    def get(self, request, report_type, project_pk):
        project = get_object_or_404(Project, pk=project_pk)
        pdf_bytes = export_variance_pdf(project)
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="variance_{project_pk}.pdf"'
        return response
