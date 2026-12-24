"""dashboard/views.py"""
from decimal import Decimal
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Sum
from django.views.generic import TemplateView

from apps.procurement.models import Purchase
from apps.projects.models import Project
from apps.reports.variance import top_variances


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "dashboard/index.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        projects = Project.objects.filter(is_active=True).select_related("created_by")

        # Budget vs spend summary
        summary = []
        for p in projects:
            spend = (
                Purchase.objects.filter(project=p)
                .aggregate(total=Sum("quantity") * 0 or Sum("quantity"))
            )
            # Actual spend = sum(quantity * unit_price)
            po_rows = Purchase.objects.filter(project=p).values("quantity", "unit_price")
            actual_spend = sum(
                r["quantity"] * r["unit_price"] for r in po_rows
            )
            summary.append(
                {
                    "project": p,
                    "budget": p.budget,
                    "spend": actual_spend,
                    "pct_used": (
                        round(float(actual_spend / p.budget * 100), 1)
                        if p.budget else 0
                    ),
                }
            )

        # Top variances across all active projects
        top_flags = []
        for p in projects:
            for row in top_variances(p, n=3):
                if row["flag"] != "OK":
                    row["project_name"] = p.name
                    row["project_pk"] = p.pk
                    top_flags.append(row)
        top_flags.sort(key=lambda r: (0 if r["flag"] == "Investigate" else 1, -(abs(r["variance_pct"] or 0))))
        top_flags = top_flags[:5]

        ctx.update(
            {
                "projects": projects,
                "budget_summary": summary,
                "top_flags": top_flags,
                "total_projects": projects.count(),
            }
        )
        return ctx
