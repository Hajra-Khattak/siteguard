"""
procurement/models.py
─────────────────────
Purchase: a PO from a supplier for a material on a project.
Delivery: one or more deliveries against a purchase.
"""
from decimal import Decimal
from django.contrib.auth.models import User
from django.db import models

from apps.projects.models import Material, Project
from apps.suppliers.models import Supplier


class Purchase(models.Model):
    """
    A purchase order: project → supplier → material.
    Multiple deliveries can be recorded against one purchase.
    """

    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="purchases"
    )
    supplier = models.ForeignKey(
        Supplier, on_delete=models.PROTECT, related_name="purchases"
    )
    material = models.ForeignKey(
        Material, on_delete=models.PROTECT, related_name="purchases"
    )
    quantity = models.DecimalField(max_digits=12, decimal_places=3)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateField()
    reference = models.CharField(
        max_length=100, blank=True, help_text="PO / invoice number"
    )
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="purchases_created"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-created_at"]

    def __str__(self):
        delivered = self.total_delivered
        remaining = self.shortfall
        status = "✓ Completed" if remaining <= 0 else f"{remaining} {self.material.unit} remaining"
        return f"PO #{self.pk}: {self.project.name} · {self.material.name} ({self.quantity} {self.material.unit}) from {self.supplier.name} [{status}]"

    @property
    def total_cost(self) -> Decimal:
        return self.quantity * self.unit_price

    @property
    def total_delivered(self) -> Decimal:
        """Net accepted quantity across all deliveries."""
        return sum(
            (d.accepted_quantity for d in self.deliveries.all()), Decimal("0.000")
        )

    @property
    def shortfall(self) -> Decimal:
        return self.quantity - self.total_delivered

    @property
    def delivery_pct(self) -> int:
        """Percentage of ordered quantity that has been delivered (0-100)."""
        if not self.quantity:
            return 0
        pct = float(self.total_delivered / self.quantity * 100)
        return min(100, int(pct))


class Delivery(models.Model):
    """One delivery event against a purchase."""

    purchase = models.ForeignKey(
        Purchase, on_delete=models.CASCADE, related_name="deliveries"
    )
    quantity_received = models.DecimalField(max_digits=12, decimal_places=3)
    defective_quantity = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        default=Decimal("0.000"),
        help_text="Quantity rejected due to defects",
    )
    date = models.DateField()
    notes = models.TextField(blank=True)
    received_by = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="deliveries_received"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date"]
        verbose_name_plural = "Deliveries"

    def __str__(self):
        return f"Delivery {self.pk} for PO #{self.purchase_id} on {self.date}"

    @property
    def accepted_quantity(self) -> Decimal:
        """Received minus defective."""
        return self.quantity_received - self.defective_quantity
