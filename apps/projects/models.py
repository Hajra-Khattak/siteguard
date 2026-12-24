"""
projects/models.py
──────────────────
Project: the top-level budget container.
Material: global catalogue entry (name + unit).
ProjectMaterial: planned quantities & rates per project.
"""
from decimal import Decimal
from django.contrib.auth.models import User
from django.db import models


class Project(models.Model):
    """A construction project with an overall budget."""

    name = models.CharField(max_length=200)
    location = models.CharField(max_length=300)
    start_date = models.DateField()
    budget = models.DecimalField(max_digits=14, decimal_places=2)
    is_active = models.BooleanField(default=True)
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="projects_created"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-start_date", "name"]

    def __str__(self):
        return self.name

    @property
    def total_planned_cost(self) -> Decimal:
        """Sum of (planned_quantity × planned_unit_rate) for all materials."""
        return sum(
            (pm.planned_cost for pm in self.materials.all()), Decimal("0.00")
        )


class Material(models.Model):
    """
    Global material catalogue.
    One entry per material type (e.g. 'OPC Cement 50 kg bag').
    """

    name = models.CharField(max_length=200, unique=True)
    unit = models.CharField(
        max_length=30,
        help_text="e.g. bags, kg, pcs, m², litres",
    )
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.unit})"


class ProjectMaterial(models.Model):
    """
    Per-project plan for a material.
    Links a material to a project with planned quantity and rate.
    """

    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="materials"
    )
    material = models.ForeignKey(
        Material, on_delete=models.PROTECT, related_name="project_materials"
    )
    planned_quantity = models.DecimalField(max_digits=12, decimal_places=3)
    planned_unit_rate = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        unique_together = ("project", "material")
        ordering = ["material__name"]

    def __str__(self):
        return f"{self.project.name} – {self.material.name}"

    @property
    def planned_cost(self) -> Decimal:
        return self.planned_quantity * self.planned_unit_rate
