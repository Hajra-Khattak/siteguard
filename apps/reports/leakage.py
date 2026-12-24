"""
reports/leakage.py
──────────────────
Budget leakage pattern detection.
Flags unusual purchase activity:
  1. Price spikes: unit_price > supplier's material average by threshold %
  2. Repeated purchases: same material from same supplier within N days
  3. Consumption faster than plan: issued rate > planned rate
"""
from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
from typing import Optional

from django.conf import settings
from django.db.models import Avg, Count, Q

from apps.inventory.models import Issue
from apps.procurement.models import Purchase
from apps.projects.models import Project, ProjectMaterial


SPIKE_THRESHOLD_PCT = getattr(settings, "PRICE_SPIKE_THRESHOLD_PCT", 20)
REPEAT_WINDOW_DAYS = 7   # purchases within this window are "repeated"


def detect_price_spikes(project: Project) -> list[dict]:
    """
    Return purchases where unit_price exceeds the project-level average
    for that material by more than SPIKE_THRESHOLD_PCT %.
    """
    purchases = Purchase.objects.filter(project=project).select_related(
        "material", "supplier"
    )

    # Build average price per material across this project
    from django.db.models import Avg
    avg_by_material: dict[int, float] = {}
    for row in (
        purchases.values("material_id")
        .annotate(avg_price=Avg("unit_price"))
    ):
        avg_by_material[row["material_id"]] = float(row["avg_price"])

    spikes = []
    for p in purchases:
        avg = avg_by_material.get(p.material_id)
        if avg and avg > 0:
            pct_above = (float(p.unit_price) - avg) / avg * 100
            if pct_above > SPIKE_THRESHOLD_PCT:
                spikes.append(
                    {
                        "purchase_id": p.pk,
                        "material": p.material.name,
                        "supplier": p.supplier.name,
                        "date": p.date,
                        "unit_price": p.unit_price,
                        "avg_price": round(avg, 2),
                        "pct_above_avg": round(pct_above, 1),
                        "reference": p.reference,
                    }
                )
    return sorted(spikes, key=lambda x: -x["pct_above_avg"])


def detect_repeat_purchases(project: Project) -> list[dict]:
    """
    Flag when the same material was purchased from the same supplier
    more than once within REPEAT_WINDOW_DAYS.
    """
    purchases = (
        Purchase.objects.filter(project=project)
        .select_related("material", "supplier")
        .order_by("material_id", "supplier_id", "date")
    )

    flags = []
    seen: dict[tuple, list] = {}
    for p in purchases:
        key = (p.material_id, p.supplier_id)
        seen.setdefault(key, []).append(p)

    for (mid, sid), group in seen.items():
        for i, p in enumerate(group):
            for prev in group[:i]:
                delta = (p.date - prev.date).days
                if 0 < delta <= REPEAT_WINDOW_DAYS:
                    flags.append(
                        {
                            "material": p.material.name,
                            "supplier": p.supplier.name,
                            "purchase_1_id": prev.pk,
                            "purchase_1_date": prev.date,
                            "purchase_2_id": p.pk,
                            "purchase_2_date": p.date,
                            "days_apart": delta,
                        }
                    )
                    break  # one flag per purchase is enough

    return flags


def detect_fast_consumption(project: Project) -> list[dict]:
    """
    Flag materials where issued > planned × (days_elapsed / project_duration).
    Uses a simple linear burn-rate model.
    """
    from datetime import date

    today = date.today()
    start = project.start_date
    if start is None:
        return []

    days_elapsed = max((today - start).days, 1)

    flags = []
    for pm in ProjectMaterial.objects.filter(project=project).select_related("material"):
        from django.db.models import Sum
        issued_agg = Issue.objects.filter(
            project=project, material=pm.material
        ).aggregate(total=Sum("quantity"))
        total_issued = issued_agg["total"] or Decimal("0")

        if pm.planned_quantity and pm.planned_quantity > 0:
            # Expected issued by now assuming linear consumption
            expected_by_now = pm.planned_quantity * Decimal(days_elapsed) / Decimal(365)
            if total_issued > expected_by_now * Decimal("1.10"):  # 10% buffer
                pct_over = float(
                    (total_issued - expected_by_now) / expected_by_now * 100
                )
                flags.append(
                    {
                        "material": pm.material.name,
                        "unit": pm.material.unit,
                        "planned": pm.planned_quantity,
                        "issued": total_issued,
                        "expected_by_now": round(expected_by_now, 3),
                        "pct_over_expected": round(pct_over, 1),
                        "days_elapsed": days_elapsed,
                    }
                )

    return sorted(flags, key=lambda x: -x["pct_over_expected"])


def leakage_summary(project: Project) -> dict:
    """Aggregate all leakage signals for a project."""
    return {
        "price_spikes": detect_price_spikes(project),
        "repeat_purchases": detect_repeat_purchases(project),
        "fast_consumption": detect_fast_consumption(project),
    }
