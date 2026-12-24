"""inventory/admin.py"""
from django.contrib import admin
from .models import Issue, StockCount


@admin.register(Issue)
class IssueAdmin(admin.ModelAdmin):
    list_display = ("pk", "project", "material", "quantity", "issued_to", "area", "date")
    list_filter = ("project", "material", "date")
    search_fields = ("issued_to", "area", "material__name")


@admin.register(StockCount)
class StockCountAdmin(admin.ModelAdmin):
    list_display = ("pk", "project", "material", "physical_quantity", "date", "counted_by")
    list_filter = ("project", "material", "date")
