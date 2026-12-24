"""
Seed demo data management command.
Run with: python manage.py seed_demo

Creates:
  - 1 project: "Greenfield Residential Complex"
  - 5 materials: Cement, Steel, Bricks, Tiles, Paint
  - 2 suppliers
  - Realistic purchase/delivery/issue/stock-count data
  - Deliberate 18-bag cement variance to trigger Investigate flag
"""
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from datetime import date, timedelta


class Command(BaseCommand):
    help = "Seed the database with a realistic demo project (cement variance included)"

    def handle(self, *args, **options):
        self.stdout.write("🏗  Seeding SiteGuard demo data...")

        # ── Imports inside handle to avoid app-load issues ────────────────────
        from apps.projects.models import Project, Material, ProjectMaterial
        from apps.suppliers.models import Supplier
        from apps.procurement.models import Purchase, Delivery
        from apps.inventory.models import Issue, StockCount
        from apps.accounts.models import UserProfile

        # ── Users ─────────────────────────────────────────────────────────────
        owner = self._get_or_create_user(
            "owner_demo", "owner@siteguard.demo", "Owner", "User", "Demo1234!"
        )
        pm = self._get_or_create_user(
            "pm_demo", "pm@siteguard.demo", "Site", "Manager", "Demo1234!"
        )
        store = self._get_or_create_user(
            "store_demo", "store@siteguard.demo", "Store", "Keeper", "Demo1234!"
        )

        UserProfile.objects.filter(user=owner).update(role="owner")
        UserProfile.objects.filter(user=pm).update(role="pm")
        UserProfile.objects.filter(user=store).update(role="store")

        self.stdout.write("  ✓ Users created")

        # ── Project ───────────────────────────────────────────────────────────
        project, _ = Project.objects.get_or_create(
            name="Greenfield Residential Complex",
            defaults={
                "location": "Block C, Lahore Road, Rawalpindi",
                "start_date": date.today() - timedelta(days=90),
                "budget": Decimal("12500000.00"),
                "description": "5-storey residential block, 30 units",
                "created_by": owner,
            },
        )
        self.stdout.write(f"  ✓ Project: {project.name}")

        # ── Materials ─────────────────────────────────────────────────────────
        mat_data = [
            ("OPC Cement (50kg bag)", "bags"),
            ("TMT Steel Bar 10mm",    "kg"),
            ("Red Clay Bricks",       "pcs"),
            ("Floor Tiles 60×60cm",   "m²"),
            ("Exterior Paint",        "litres"),
        ]
        materials = {}
        for name, unit in mat_data:
            m, _ = Material.objects.get_or_create(name=name, defaults={"unit": unit})
            materials[name] = m
        self.stdout.write(f"  ✓ {len(materials)} materials")

        cement  = materials["OPC Cement (50kg bag)"]
        steel   = materials["TMT Steel Bar 10mm"]
        bricks  = materials["Red Clay Bricks"]
        tiles   = materials["Floor Tiles 60×60cm"]
        paint   = materials["Exterior Paint"]

        # ── Project Materials (plan) ──────────────────────────────────────────
        pm_plan = [
            (cement, Decimal("500"),   Decimal("1200.00")),
            (steel,  Decimal("2000"),  Decimal("210.00")),
            (bricks, Decimal("10000"), Decimal("12.00")),
            (tiles,  Decimal("300"),   Decimal("850.00")),
            (paint,  Decimal("400"),   Decimal("350.00")),
        ]
        for mat, qty, rate in pm_plan:
            ProjectMaterial.objects.get_or_create(
                project=project,
                material=mat,
                defaults={"planned_quantity": qty, "planned_unit_rate": rate},
            )
        self.stdout.write("  ✓ Project material plan")

        # ── Suppliers ─────────────────────────────────────────────────────────
        sup1, _ = Supplier.objects.get_or_create(
            name="AlphaBuilds Trading Co.",
            defaults={
                "contact_name": "Ahmed Farooq",
                "phone": "+92-300-1234567",
                "email": "ahmed@alphabuilds.demo",
            },
        )
        sup2, _ = Supplier.objects.get_or_create(
            name="PakCon Materials Ltd.",
            defaults={
                "contact_name": "Sara Malik",
                "phone": "+92-321-7654321",
                "email": "sara@pakcon.demo",
            },
        )
        self.stdout.write("  ✓ Suppliers")

        today = date.today()
        d = lambda n: today - timedelta(days=n)  # noqa: E731

        # ── Purchases ─────────────────────────────────────────────────────────
        # Cement – purchased 500 bags total
        p_cem1 = self._purchase(project, sup1, cement, Decimal("300"), Decimal("1200"), d(80), "PO-001", owner)
        p_cem2 = self._purchase(project, sup1, cement, Decimal("200"), Decimal("1200"), d(50), "PO-005", owner)

        # Steel – purchased 2050 kg
        p_steel = self._purchase(project, sup1, steel, Decimal("2050"), Decimal("205"), d(75), "PO-002", owner)

        # Bricks – purchased 10200 pcs
        p_bricks = self._purchase(project, sup2, bricks, Decimal("10200"), Decimal("12"), d(70), "PO-003", owner)

        # Tiles – purchased 310 m²
        p_tiles = self._purchase(project, sup2, tiles, Decimal("310"), Decimal("860"), d(40), "PO-004", owner)

        # Paint – purchased 420 L
        p_paint = self._purchase(project, sup2, paint, Decimal("420"), Decimal("348"), d(30), "PO-006", owner)

        self.stdout.write("  ✓ Purchases")

        # ── Deliveries ────────────────────────────────────────────────────────
        # Cement: delivered 498/500 (2 bag shortfall by supplier)
        self._deliver(p_cem1, Decimal("295"), Decimal("0"), d(77), store)
        self._deliver(p_cem1, Decimal("3"),   Decimal("0"), d(70), store)
        self._deliver(p_cem2, Decimal("200"), Decimal("0"), d(47), store)
        # Total delivered = 498; issued below will be 480; stock count = 0 → variance = 18

        # Steel: delivered 2040 kg (10 kg shortfall), 5 kg defective
        self._deliver(p_steel, Decimal("2040"), Decimal("5"), d(72), store)

        # Bricks: delivered 10150 (50 short)
        self._deliver(p_bricks, Decimal("10150"), Decimal("0"), d(68), store)

        # Tiles: delivered 308 m²
        self._deliver(p_tiles, Decimal("308"), Decimal("0"), d(37), store)

        # Paint: delivered 415 L
        self._deliver(p_paint, Decimal("415"), Decimal("0"), d(28), store)

        self.stdout.write("  ✓ Deliveries")

        # ── Issues ────────────────────────────────────────────────────────────
        # Cement: issued 480 bags across multiple teams
        self._issue(project, cement, Decimal("120"), "Foundation Team", "Foundation Zone A", d(75), store)
        self._issue(project, cement, Decimal("100"), "Slab Team",       "Floor 1 Slab",     d(60), store)
        self._issue(project, cement, Decimal("130"), "Wall Team",       "Block C Walls",    d(45), store)
        self._issue(project, cement, Decimal("130"), "Wall Team",       "Block D Walls",    d(30), store)
        # Total issued cement = 480; expected stock = 498 − 480 = 18

        # Steel: issued 1980 kg
        self._issue(project, steel,  Decimal("1200"), "Rebar Team",    "Foundation",       d(70), store)
        self._issue(project, steel,  Decimal("780"),  "Rebar Team",    "Floor 1 Columns",  d(55), store)

        # Bricks: issued 9900 pcs
        self._issue(project, bricks, Decimal("5000"), "Masonry Team",  "East Wing",        d(65), store)
        self._issue(project, bricks, Decimal("4900"), "Masonry Team",  "West Wing",        d(40), store)

        # Tiles: issued 285 m²
        self._issue(project, tiles,  Decimal("285"),  "Finishing Team","Ground Floor",     d(20), store)

        # Paint: issued 390 L
        self._issue(project, paint,  Decimal("200"),  "Paint Team",    "Block A Exterior", d(15), store)
        self._issue(project, paint,  Decimal("190"),  "Paint Team",    "Block B Exterior", d(7),  store)

        self.stdout.write("  ✓ Issues")

        # ── Stock Counts ──────────────────────────────────────────────────────
        # Cement: physical count = 0 bags (triggers 18-bag Investigate flag)
        self._stockcount(project, cement, Decimal("0"),   d(2), store, "Full site sweep – no cement bags found in store")
        # Steel: physical 55 kg remaining (expected 55 = 2040−5−1980; OK)
        self._stockcount(project, steel,  Decimal("55"),  d(2), store)
        # Bricks: physical 230 pcs (expected 250 → 20 short, Watch)
        self._stockcount(project, bricks, Decimal("230"), d(2), store)
        # Tiles: physical 23 m² (expected 23; OK)
        self._stockcount(project, tiles,  Decimal("23"),  d(2), store)
        # Paint: physical 25 L (expected 25; OK)
        self._stockcount(project, paint,  Decimal("25"),  d(2), store)

        self.stdout.write("  ✓ Stock counts")

        self.stdout.write(self.style.SUCCESS(
            "\n✅  Demo seed complete!\n"
            "   Login: owner_demo / pm_demo / store_demo  (password: Demo1234!)\n"
            "   The cement variance of 18 bags will show as 🔴 Investigate\n"
        ))

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _get_or_create_user(self, username, email, first, last, password):
        from django.contrib.auth.models import User
        u, created = User.objects.get_or_create(
            username=username,
            defaults={"email": email, "first_name": first, "last_name": last},
        )
        if created:
            u.set_password(password)
            u.save()
        return u

    def _purchase(self, project, supplier, material, qty, price, dt, ref, user):
        from apps.procurement.models import Purchase
        p, _ = Purchase.objects.get_or_create(
            project=project,
            supplier=supplier,
            material=material,
            reference=ref,
            defaults={
                "quantity": qty,
                "unit_price": price,
                "date": dt,
                "created_by": user,
            },
        )
        return p

    def _deliver(self, purchase, qty_received, defective, dt, user):
        from apps.procurement.models import Delivery
        Delivery.objects.get_or_create(
            purchase=purchase,
            date=dt,
            defaults={
                "quantity_received": qty_received,
                "defective_quantity": defective,
                "received_by": user,
            },
        )

    def _issue(self, project, material, qty, issued_to, area, dt, user):
        from apps.inventory.models import Issue
        Issue.objects.get_or_create(
            project=project,
            material=material,
            issued_to=issued_to,
            area=area,
            date=dt,
            defaults={"quantity": qty, "issued_by": user},
        )

    def _stockcount(self, project, material, physical_qty, dt, user, notes=""):
        from apps.inventory.models import StockCount
        StockCount.objects.get_or_create(
            project=project,
            material=material,
            date=dt,
            defaults={
                "physical_quantity": physical_qty,
                "counted_by": user,
                "notes": notes,
            },
        )
