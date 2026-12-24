"""
inventory/models.py
───────────────────
Issue: material issued from site store to a work area.
StockCount: physical stock count at a point in time.
"""
from django.contrib.auth.models import User
from django.db import models

from apps.projects.models import Material, Project


class Issue(models.Model):
    """Material issued from the store to a work team or area."""

    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="issues"
    )
    material = models.ForeignKey(
        Material, on_delete=models.PROTECT, related_name="issues"
    )
    quantity = models.DecimalField(max_digits=12, decimal_places=3)
    issued_to = models.CharField(max_length=200, help_text="Name / team receiving material")
    area = models.CharField(max_length=200, help_text="Site section or zone")
    date = models.DateField()
    notes = models.TextField(blank=True)
    issued_by = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="issues_made"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-created_at"]

    def __str__(self):
        return f"Issue #{self.pk} – {self.quantity} {self.material.unit} of {self.material.name}"


class StockCount(models.Model):
    """
    Physical stock count for a material on a project at a specific date.
    The variance report uses the LATEST count per material.
    """

    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="stock_counts"
    )
    material = models.ForeignKey(
        Material, on_delete=models.PROTECT, related_name="stock_counts"
    )
    physical_quantity = models.DecimalField(max_digits=12, decimal_places=3)
    date = models.DateField()
    counted_by = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="stock_counts_made"
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-created_at"]
        verbose_name = "Stock Count"
        verbose_name_plural = "Stock Counts"

    def __str__(self):
        return (
            f"StockCount #{self.pk} – {self.material.name} "
            f"@ {self.project.name} on {self.date}"
        )
