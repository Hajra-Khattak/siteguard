"""
reports/supplier_score.py
─────────────────────────
Supplier reliability score (0–100).

Formula (transparent, displayed in the UI):
  score = 100
        − (delivery_shortfall_rate × 100 × 0.40)   ← 40 pts for delivery
        − (defect_rate             × 100 × 0.30)   ← 30 pts for quality
        − (price_spike_rate        × 100 × 0.20)   ← 20 pts for price
        − (late_delivery_rate      × 100 × 0.10)   ← 10 pts for timeliness
  clamped to [0, 100]

All rates are values between 0.0 and 1.0.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

from django.conf import settings
from django.db.models import Avg, Count, F, FloatField, Q, Sum
from django.db.models.functions import Cast

from apps.procurement.models import Delivery, Purchase
from apps.suppliers.models import Supplier


@dataclass
class SupplierScoreDetail:
    """Full breakdown of a supplier's reliability score."""

    supplier_id: int
    supplier_name: str
    score: float                      # 0–100

    total_purchases: int
    total_deliveries: int

    # Rate components (0.0 – 1.0)
    delivery_shortfall_rate: float    # purchases with net delivered < ordered
    defect_rate: float                # defective / total_received
    price_spike_rate: float           # purchases > avg price by threshold
    late_delivery_rate: float         # deliveries after purchase date (placeholder)

    # Averages per material (list of dicts for the UI table)
    avg_prices: list[dict]


def _get_weights() -> dict[str, float]:
    return getattr(
        settings,
        "SUPPLIER_SCORE_WEIGHTS",
        {
            "delivery_shortfall": 0.40,
            "defect_rate": 0.30,
            "price_spike": 0.20,
            "late_delivery": 0.10,
        },
    )


def compute_supplier_score(supplier: Supplier) -> SupplierScoreDetail:
    """
    Compute reliability score for a single supplier across all projects.
    Returns a SupplierScoreDetail dataclass.
    """
    weights = _get_weights()
    spike_threshold = getattr(settings, "PRICE_SPIKE_THRESHOLD_PCT", 20) / 100

    purchases = Purchase.objects.filter(supplier=supplier)
    total_purchases = purchases.count()

    # ── Delivery shortfall rate ────────────────────────────────────────────
    # A purchase has a shortfall when net delivered < ordered quantity.
    shortfall_count = 0
    if total_purchases > 0:
        for p in purchases.prefetch_related("deliveries"):
            if p.total_delivered < p.quantity:
                shortfall_count += 1
        delivery_shortfall_rate = shortfall_count / total_purchases
    else:
        delivery_shortfall_rate = 0.0

    # ── Defect rate ────────────────────────────────────────────────────────
    delivery_qs = Delivery.objects.filter(purchase__supplier=supplier)
    total_deliveries = delivery_qs.count()

    agg = delivery_qs.aggregate(
        sum_received=Sum("quantity_received"),
        sum_defective=Sum("defective_quantity"),
    )
    sum_received = float(agg["sum_received"] or 0)
    sum_defective = float(agg["sum_defective"] or 0)
    defect_rate = (sum_defective / sum_received) if sum_received > 0 else 0.0

    # ── Price spike rate ───────────────────────────────────────────────────
    # For each material, compare each purchase price to the supplier's average.
    spike_count = 0
    material_prices: dict[int, list[float]] = {}
    for p in purchases.select_related("material"):
        material_prices.setdefault(p.material_id, []).append(float(p.unit_price))

    avg_prices_list = []
    for mid, prices in material_prices.items():
        avg_p = sum(prices) / len(prices)
        mat_name = purchases.filter(material_id=mid).first().material.name
        avg_prices_list.append(
            {
                "material_id": mid,
                "material_name": mat_name,
                "avg_unit_price": round(avg_p, 2),
                "purchase_count": len(prices),
            }
        )
        for price in prices:
            if price > avg_p * (1 + spike_threshold):
                spike_count += 1

    price_spike_rate = (spike_count / total_purchases) if total_purchases > 0 else 0.0

    # ── Late delivery rate ─────────────────────────────────────────────────
    # A delivery is "late" when delivery.date > purchase.date
    # (simple heuristic; real logic can compare against agreed lead time)
    late_count = Delivery.objects.filter(
        purchase__supplier=supplier,
        date__gt=F("purchase__date"),
    ).count()
    late_delivery_rate = (late_count / total_deliveries) if total_deliveries > 0 else 0.0

    # ── Score ──────────────────────────────────────────────────────────────
    deductions = (
        delivery_shortfall_rate * 100 * weights["delivery_shortfall"]
        + defect_rate * 100 * weights["defect_rate"]
        + price_spike_rate * 100 * weights["price_spike"]
        + late_delivery_rate * 100 * weights["late_delivery"]
    )
    score = max(0.0, min(100.0, 100.0 - deductions))

    return SupplierScoreDetail(
        supplier_id=supplier.pk,
        supplier_name=supplier.name,
        score=round(score, 1),
        total_purchases=total_purchases,
        total_deliveries=total_deliveries,
        delivery_shortfall_rate=round(delivery_shortfall_rate, 4),
        defect_rate=round(defect_rate, 4),
        price_spike_rate=round(price_spike_rate, 4),
        late_delivery_rate=round(late_delivery_rate, 4),
        avg_prices=sorted(avg_prices_list, key=lambda x: x["material_name"]),
    )


def all_supplier_scores() -> list[SupplierScoreDetail]:
    """Compute scores for every active supplier, sorted best → worst."""
    suppliers = Supplier.objects.filter(is_active=True)
    scores = [compute_supplier_score(s) for s in suppliers]
    return sorted(scores, key=lambda s: -s.score)
