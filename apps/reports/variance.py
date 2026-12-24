"""
reports/variance.py
───────────────────
Core material variance calculation.
Pure Python & Django ORM aggregation (with optional pandas DataFrame conversion
when pandas is available, robust against environment-restricted C-extensions).

Formula per material in a project:
  planned          → ProjectMaterial.planned_quantity
  purchased        → SUM(Purchase.quantity)
  delivered        → SUM(Delivery.accepted_quantity)  [received − defective]
  issued           → SUM(Issue.quantity)
  expected_stock   → delivered − issued
  physical_stock   → latest StockCount.physical_quantity (None if no count)
  variance         → expected_stock − physical_stock   (None if no count)
  variance_pct     → variance / planned × 100          (None if planned == 0)
  flag             → OK / Watch / Investigate (from settings thresholds)
"""
from __future__ import annotations

from decimal import Decimal
from typing import Optional

from django.conf import settings
from django.db.models import Sum

from apps.inventory.models import Issue, StockCount
from apps.procurement.models import Delivery, Purchase
from apps.projects.models import Project, ProjectMaterial

# Safe pandas import with fallback
try:
    import pandas as pd
    HAS_PANDAS = True
except Exception:
    HAS_PANDAS = False


# ── Flag constants ────────────────────────────────────────────────────────────

FLAG_OK = "OK"
FLAG_WATCH = "Watch"
FLAG_INVESTIGATE = "Investigate"


def _get_thresholds() -> tuple[float, float]:
    """Return (ok_pct, watch_pct) from Django settings."""
    thresholds = getattr(settings, "VARIANCE_THRESHOLDS", {"ok": 3, "watch": 10})
    return float(thresholds["ok"]), float(thresholds["watch"])


def _flag_from_pct(variance_pct: Optional[float]) -> str:
    """
    Map a variance percentage to a flag string.
    None (no physical count) always returns Watch so attention is drawn.
    """
    if variance_pct is None:
        return FLAG_WATCH
    ok_pct, watch_pct = _get_thresholds()
    abs_pct = abs(variance_pct)
    if abs_pct <= ok_pct:
        return FLAG_OK
    if abs_pct <= watch_pct:
        return FLAG_WATCH
    return FLAG_INVESTIGATE


# ── Main calculation ──────────────────────────────────────────────────────────

def compute_variance_report(project: Project) -> list[dict]:
    """
    Return a list of dicts, one per ProjectMaterial, with all variance columns.
    Uses robust aggregations and supports downstream pandas analysis.

    Each dict contains:
      material_id, material_name, unit,
      planned, planned_cost, purchased, delivered, issued,
      expected_stock, physical_stock, variance, variance_pct, flag
    """

    pm_qs = (
        ProjectMaterial.objects
        .filter(project=project)
        .select_related("material")
        .order_by("material__name")
    )

    if not pm_qs.exists():
        return []

    material_ids = list(pm_qs.values_list("material_id", flat=True))

    # ── Aggregate purchases ───────────────────────────────────────────────────
    purchases_agg = (
        Purchase.objects
        .filter(project=project, material_id__in=material_ids)
        .values("material_id")
        .annotate(total_purchased=Sum("quantity"))
    )
    purchased_map: dict[int, Decimal] = {
        row["material_id"]: row["total_purchased"] or Decimal("0")
        for row in purchases_agg
    }

    # ── Aggregate deliveries (accepted = received − defective) ────────────────
    deliveries_agg = (
        Delivery.objects
        .filter(purchase__project=project, purchase__material_id__in=material_ids)
        .values("purchase__material_id")
        .annotate(
            total_received=Sum("quantity_received"),
            total_defective=Sum("defective_quantity"),
        )
    )
    delivered_map: dict[int, Decimal] = {}
    for row in deliveries_agg:
        mid = row["purchase__material_id"]
        received = row["total_received"] or Decimal("0")
        defective = row["total_defective"] or Decimal("0")
        delivered_map[mid] = received - defective

    # ── Aggregate issues ──────────────────────────────────────────────────────
    issues_agg = (
        Issue.objects
        .filter(project=project, material_id__in=material_ids)
        .values("material_id")
        .annotate(total_issued=Sum("quantity"))
    )
    issued_map: dict[int, Decimal] = {
        row["material_id"]: row["total_issued"] or Decimal("0")
        for row in issues_agg
    }

    # ── Latest stock count per material ───────────────────────────────────────
    latest_counts: dict[int, Optional[Decimal]] = {}
    for mid in material_ids:
        latest = (
            StockCount.objects
            .filter(project=project, material_id=mid)
            .order_by("-date", "-created_at")
            .values_list("physical_quantity", flat=True)
            .first()
        )
        latest_counts[mid] = latest  # may be None

    # ── Build rows ────────────────────────────────────────────────────────────
    rows = []
    for pm in pm_qs:
        mid = pm.material_id
        planned = pm.planned_quantity
        purchased = purchased_map.get(mid, Decimal("0"))
        delivered = delivered_map.get(mid, Decimal("0"))
        issued = issued_map.get(mid, Decimal("0"))
        expected_stock = delivered - issued
        physical_stock = latest_counts.get(mid)

        if physical_stock is not None:
            variance = expected_stock - physical_stock
            if planned and planned != 0:
                variance_pct = float(variance / planned * 100)
            else:
                variance_pct = None
        else:
            variance = None
            variance_pct = None

        flag = _flag_from_pct(variance_pct)

        # ── Supplier breakdown for this material ─────────────────────────────
        sup_purchases = (
            Purchase.objects
            .filter(project=project, material_id=mid)
            .select_related("supplier")
            .order_by("supplier__name")
        )
        supplier_data: dict[int, dict] = {}
        for sp in sup_purchases:
            sid = sp.supplier_id
            if sid not in supplier_data:
                supplier_data[sid] = {
                    "supplier_id": sid,
                    "supplier_name": sp.supplier.name,
                    "purchased": Decimal("0"),
                    "delivered": Decimal("0"),
                    "order_count": 0,
                }
            supplier_data[sid]["purchased"] += sp.quantity
            supplier_data[sid]["order_count"] += 1
            for d in sp.deliveries.all():
                supplier_data[sid]["delivered"] += d.accepted_quantity

        rows.append(
            {
                "material_id": mid,
                "material_name": pm.material.name,
                "unit": pm.material.unit,
                "planned": planned,
                "planned_cost": pm.planned_cost,
                "purchased": purchased,
                "delivered": delivered,
                "issued": issued,
                "expected_stock": expected_stock,
                "physical_stock": physical_stock,
                "variance": variance,
                "variance_pct": variance_pct,
                "flag": flag,
                "supplier_breakdown": list(supplier_data.values()),
            }
        )

    return rows


def compute_variance_dataframe(project: Project):
    """Return the variance report as a pandas DataFrame if pandas is available."""
    rows = compute_variance_report(project)
    if HAS_PANDAS:
        return pd.DataFrame(rows)
    return rows


def top_variances(project: Project, n: int = 5) -> list[dict]:
    """Return top N materials by absolute variance (Investigate/Watch first)."""
    rows = compute_variance_report(project)
    priority = {FLAG_INVESTIGATE: 0, FLAG_WATCH: 1, FLAG_OK: 2}
    rows.sort(
        key=lambda r: (
            priority.get(r["flag"], 3),
            -(abs(r["variance_pct"]) if r["variance_pct"] is not None else 0),
        )
    )
    return rows[:n]
