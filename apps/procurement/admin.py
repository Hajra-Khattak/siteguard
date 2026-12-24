"""procurement/admin.py"""
from django.contrib import admin
from .models import Purchase, Delivery


class DeliveryInline(admin.TabularInline):
    model = Delivery
    extra = 0
    fields = ("date", "quantity_received", "defective_quantity", "received_by", "notes")
    readonly_fields = ("received_by",)

    def get_readonly_fields(self, request, obj=None):
        return []


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = (
        "pk", "project", "supplier", "material", "quantity", "unit_price", "date", "reference"
    )
    list_filter = ("project", "supplier", "material", "date")
    search_fields = ("reference", "supplier__name", "material__name")
    inlines = [DeliveryInline]


@admin.register(Delivery)
class DeliveryAdmin(admin.ModelAdmin):
    list_display = (
        "pk", "purchase", "quantity_received", "defective_quantity", "date", "received_by"
    )
    list_filter = ("date",)
