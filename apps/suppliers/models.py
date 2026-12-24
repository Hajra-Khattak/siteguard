"""
suppliers/models.py
───────────────────
Supplier master data.
Analytics logic lives in reports/supplier_score.py.
"""
from django.db import models


class Supplier(models.Model):
    """A material supplier / vendor."""

    name = models.CharField(max_length=200)
    contact_name = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name
