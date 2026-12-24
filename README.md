# SiteGuard

> **"Where is my construction budget disappearing?"**

SiteGuard is a web application tailored for small and mid-size construction contractors. It solves material budget leakage by comparing planned materials, purchases, verified deliveries, issued items, and physical store counts.

---

## 🛠 Tech Stack

- **Backend:** Python 3.11+, Django 5, SQLite (development) / PostgreSQL-ready (production)
- **Frontend:** Django Templates + HTMX (interactivity), Chart.js (via CDN)
- **Styling:** Bespoke "site ledger meets blueprint" design system built purely with CSS custom properties (variables), vanilla JavaScript (no Bootstrap, no Tailwind)
- **Calculations & Exports:** pandas, openpyxl (Excel exports), reportlab (PDF exports)

---

## 🏗 Key Features

1. **Material Variance Report:**
   - Real-time calculation of **Planned**, **Purchased**, **Delivered**, **Issued**, **Expected Remaining Stock** (`Delivered - Issued`), and **Physical Stock** (latest count).
   - Unexplained difference: `Expected Stock - Physical Stock`.
   - Categorized by configurable severity thresholds: **🟢 OK** ($\le 3\%$), **🟡 Watch** ($3\% - 10\%$), and **🔴 Investigate** ($> 10\%$).
   - Objective, professional phrasing: *"Unexplained variance: requires physical verification"* — zero accusatory language.
2. **Dashboard:**
   - Budget vs. spend progress tracking across all active projects.
   - Top 5 materials by unexplained variance.
   - Project health metrics and alerts.
3. **Delivery Verification:**
   - Reconciles Purchase Orders vs. actual delivered quantities and defect counts.
   - Flags delivery shortfalls and vendor discrepancies.
4. **Supplier Reliability Score (0–100):**
   - Transparent, audit-ready reliability formula:
     $$\text{Score} = 100 - (\text{Shortfall Rate} \times 40) - (\text{Defect Rate} \times 30) - (\text{Price Spike Rate} \times 20) - (\text{Late Rate} \times 10)$$
   - Full material price history and vendor contact tracking.
5. **Budget Leakage Detection:**
   - **Price spikes:** purchases $>20\%$ above project average.
   - **Repeated purchases:** same item from the same supplier within 7 days.
   - **Faster-than-plan consumption:** burn-rate exceeding linear timeline estimates.
6. **Fast Store Entry Screens:**
   - High-contrast, mobile-first forms designed for site storekeepers to log issues and counts in under 15 seconds.
7. **Role-Based Access Control:**
   - **Owner / Project Manager:** Full financial, variance, and analytical overview.
   - **Storekeeper:** Streamlined data-entry interfaces.
8. **One-Click Exports:**
   - Download the full Material Variance Report as formatted Excel (`.xlsx`) or PDF (`.pdf`) documents.

---

## 🚀 Getting Started

### 1. Prerequisites
- Python 3.11+
- Virtual environment (recommended)

### 2. Installation
```bash
git clone <repo-url>
cd SiteGuard

# Create and activate virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Setup Database & Demo Data
```bash
python manage.py migrate
python manage.py seed_demo
```

### 4. Run Development Server
```bash
python manage.py runserver
```
Visit `http://127.0.0.1:8000/` in your browser.

---

## 👥 Demo Accounts

The `seed_demo` command provisions a realistic project (*"Greenfield Residential Complex"*) with 5 tracked materials, vendor histories, and a deliberate **18-bag cement shortfall** that highlights the **🔴 Investigate** state.

| Role | Username | Password | Access Scope |
| :--- | :--- | :--- | :--- |
| **Owner** | `owner_demo` | `Demo1234!` | Full dashboard, reports, settings, projects |
| **Project Manager** | `pm_demo` | `Demo1234!` | Projects, variance, deliveries, suppliers |
| **Storekeeper** | `store_demo` | `Demo1234!` | Fast entry screens (Issue & Stock Count) |

---

## 🧪 Running Automated Tests

SiteGuard includes unit test coverage for the core variance calculation and supplier reliability scoring formulas:

```bash
python manage.py test tests
```

---

## 📸 Verification & Screenshot Checklist

When taking screenshots or reviewing the app in action:

- [ ] **Landing Page (`/`):** Hero section explaining the budget leakage dilemma with the cement card demo, 3-step workflow, and feature cards.
- [ ] **Dark Mode / Light Mode Toggle:** Click the moon/sun icon in the topbar; verify persistent transition across views with zero flicker.
- [ ] **Dashboard (`/dashboard/`):** Budget vs spend progress bars, summary stats, and top flagged materials.
- [ ] **Material Variance Report (`/reports/variance/1/`):** The 18-bag cement difference flagged with **🔴 Investigate**, Chart.js horizontal bar graph, and formula breakdown.
- [ ] **Excel & PDF Exports:** Click **⬇ Excel** and **⬇ PDF** in the topbar of the variance report to verify generation.
- [ ] **Budget Leakage View (`/reports/leakage/1/`):** Price spike and burn-rate tables.
- [ ] **Supplier Analytics (`/reports/suppliers/`):** Circular reliability score rings (85+ green, 60-84 orange, <60 red) and transparent formula breakdown.
- [ ] **Fast Entry Forms (`/inventory/issue/add/`, `/inventory/stockcount/add/`):** Mobile layout at 375px viewport with large touch targets and instant recent entries table.
