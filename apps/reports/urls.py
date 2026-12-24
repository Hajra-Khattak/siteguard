"""reports/urls.py"""
from django.urls import path
from . import views

urlpatterns = [
    path("variance/<int:project_pk>/",    views.VarianceReportView.as_view(),     name="variance-report"),
    path("leakage/",                      views.LeakageHubView.as_view(),         name="leakage-hub"),
    path("leakage/<int:project_pk>/",     views.LeakageView.as_view(),            name="leakage-report"),
    path("suppliers/",                    views.SupplierPerformanceView.as_view(), name="supplier-performance"),
    path("export/<str:report_type>/<int:project_pk>/excel/",
         views.ExportExcelView.as_view(), name="export-excel"),
    path("export/<str:report_type>/<int:project_pk>/pdf/",
         views.ExportPdfView.as_view(),   name="export-pdf"),
]
