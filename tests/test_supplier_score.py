"""
tests/test_supplier_score.py
─────────────────────────────
Unit tests for the supplier reliability score.
"""
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")
django.setup()

from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase, override_settings

from apps.procurement.models import Delivery, Purchase
from apps.projects.models import Material, Project
from apps.reports.supplier_score import compute_supplier_score
from apps.suppliers.models import Supplier


WEIGHTS = {
    "delivery_shortfall": 0.40,
    "defect_rate": 0.30,
    "price_spike": 0.20,
    "late_delivery": 0.10,
}


class SupplierScoreTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user("scorer_test", password="pass")
        self.supplier = Supplier.objects.create(name="ScoreTest Supplier")
        self.project = Project.objects.create(
            name="Score Test Project",
            location="Somewhere",
            start_date=date(2025, 1, 1),
            budget=Decimal("500000"),
            created_by=self.user,
        )
        self.material = Material.objects.create(name="ScoreTest Cement", unit="bags")

    def _purchase(self, qty, price, dt):
        return Purchase.objects.create(
            project=self.project,
            supplier=self.supplier,
            material=self.material,
            quantity=qty,
            unit_price=price,
            date=dt,
            created_by=self.user,
        )

    def _deliver(self, purchase, received, defective=Decimal("0"), dt=None):
        return Delivery.objects.create(
            purchase=purchase,
            quantity_received=received,
            defective_quantity=defective,
            date=dt or purchase.date,
            received_by=self.user,
        )

    def test_perfect_supplier_scores_100(self):
        """
        A supplier with no shortfalls, no defects, no spikes, no late deliveries
        should score 100.
        """
        p = self._purchase(Decimal("100"), Decimal("1000"), date(2025, 2, 1))
        self._deliver(p, Decimal("100"), dt=date(2025, 2, 1))  # same day = not late
        detail = compute_supplier_score(self.supplier)
        self.assertEqual(detail.score, 100.0)
        self.assertEqual(detail.delivery_shortfall_rate, 0.0)
        self.assertEqual(detail.defect_rate, 0.0)
        self.assertEqual(detail.price_spike_rate, 0.0)
        self.assertEqual(detail.late_delivery_rate, 0.0)

    def test_no_purchases_scores_100(self):
        """A supplier with no history defaults to 100 (innocent until proven otherwise)."""
        new_supplier = Supplier.objects.create(name="Brand New Supplier")
        detail = compute_supplier_score(new_supplier)
        self.assertEqual(detail.score, 100.0)

    @override_settings(SUPPLIER_SCORE_WEIGHTS=WEIGHTS, PRICE_SPIKE_THRESHOLD_PCT=20)
    def test_shortfall_reduces_score(self):
        """
        1 out of 1 purchases has a shortfall → shortfall_rate = 1.0
        deduction = 1.0 × 100 × 0.40 = 40 → score = 60
        """
        p = self._purchase(Decimal("100"), Decimal("1000"), date(2025, 2, 1))
        self._deliver(p, Decimal("80"), dt=date(2025, 2, 1))  # shortfall of 20
        detail = compute_supplier_score(self.supplier)
        self.assertEqual(detail.delivery_shortfall_rate, 1.0)
        self.assertAlmostEqual(detail.score, 60.0, places=1)

    @override_settings(SUPPLIER_SCORE_WEIGHTS=WEIGHTS, PRICE_SPIKE_THRESHOLD_PCT=20)
    def test_defect_rate_reduces_score(self):
        """
        defective=50 of 150 received across deliveries, where total delivered is 100 net accepted
        so that there is no delivery shortfall.
        ordered 100, received 150, defective 50 -> net accepted 100 (no shortfall).
        sum_defective=50, sum_received=150 -> defect_rate = 50/150 = 1/3 (approx 0.3333)
        deduction = 1/3 * 100 * 0.30 = 10 -> score = 90
        Or with 100 ordered, 100 received, 50 defective -> net accepted 50 -> shortfall rate = 1.0 (deduction 40)
        + defect rate = 0.5 (deduction 15) -> total deduction 55 -> score = 45.0.
        """
        p = self._purchase(Decimal("100"), Decimal("1000"), date(2025, 2, 1))
        self._deliver(p, Decimal("100"), defective=Decimal("50"), dt=date(2025, 2, 1))
        detail = compute_supplier_score(self.supplier)
        self.assertAlmostEqual(detail.defect_rate, 0.5, places=2)
        # Note: shortfall rate is also 1.0 here because accepted = 50 < 100 ordered.
        # Total deduction: 1.0 * 40 + 0.5 * 30 = 55 -> score = 45.0
        self.assertAlmostEqual(detail.score, 45.0, places=1)

    @override_settings(SUPPLIER_SCORE_WEIGHTS=WEIGHTS, PRICE_SPIKE_THRESHOLD_PCT=20)
    def test_price_spike_reduces_score(self):
        """
        1st purchase at 1000, 2nd at 1600.
        avg = 1300.
        1600 is (1600 - 1300)/1300 = 23.07% above average (> 20% threshold).
        spike_count = 1, total_purchases = 2 → spike_rate = 0.5
        deduction = 0.5 × 100 × 0.20 = 10 → score = 90
        """
        p1 = self._purchase(Decimal("100"), Decimal("1000"), date(2025, 2, 1))
        p2 = self._purchase(Decimal("100"), Decimal("1600"), date(2025, 3, 1))
        self._deliver(p1, Decimal("100"), dt=date(2025, 2, 1))
        self._deliver(p2, Decimal("100"), dt=date(2025, 3, 1))
        detail = compute_supplier_score(self.supplier)
        self.assertAlmostEqual(detail.price_spike_rate, 0.5, places=2)
        self.assertAlmostEqual(detail.score, 90.0, places=1)

    @override_settings(SUPPLIER_SCORE_WEIGHTS=WEIGHTS, PRICE_SPIKE_THRESHOLD_PCT=20)
    def test_score_clamped_to_zero(self):
        """Score never goes below 0 even with catastrophic metrics."""
        # 100% shortfall + 100% defects + 100% spikes
        p1 = self._purchase(Decimal("100"), Decimal("1000"), date(2025, 2, 1))
        p2 = self._purchase(Decimal("100"), Decimal("2000"), date(2025, 3, 1))
        # Deliver nothing (shortfall)
        # Deliver with all defective
        self._deliver(p1, Decimal("1"), defective=Decimal("1"), dt=date(2025, 2, 1))
        self._deliver(p2, Decimal("1"), defective=Decimal("1"), dt=date(2025, 3, 1))
        detail = compute_supplier_score(self.supplier)
        self.assertGreaterEqual(detail.score, 0.0)
        self.assertLessEqual(detail.score, 100.0)
