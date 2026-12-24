"""
reports/export.py
─────────────────
Export the variance report to Excel (openpyxl) and PDF (reportlab).
Both functions return the file object / bytes; the view handles the response.
"""
from __future__ import annotations

from decimal import Decimal
from io import BytesIO

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from apps.projects.models import Project
from .variance import compute_variance_report

# ── Colour palette matching the SiteGuard design system ──────────────────────
COL_SLATE   = "1E2A32"
COL_BLUE    = "1F4E79"
COL_GREEN   = "2E9E6B"
COL_ORANGE  = "F26B1D"
COL_RED     = "C0392B"
COL_LIGHT   = "F7F5F0"
COL_WHITE   = "FFFFFF"

FLAG_FILL = {
    "OK":          PatternFill("solid", fgColor=COL_GREEN),
    "Watch":       PatternFill("solid", fgColor=COL_ORANGE),
    "Investigate": PatternFill("solid", fgColor=COL_RED),
}


# ── Excel export ──────────────────────────────────────────────────────────────

def export_variance_excel(project: Project) -> openpyxl.Workbook:
    """Return an openpyxl Workbook for the variance report."""
    rows = compute_variance_report(project)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Material Variance"

    # Title
    ws.merge_cells("A1:L1")
    title_cell = ws["A1"]
    title_cell.value = f"Material Variance Report — {project.name}"
    title_cell.font = Font(bold=True, size=14, color=COL_WHITE)
    title_cell.fill = PatternFill("solid", fgColor=COL_BLUE)
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 28

    # Subtitle
    ws.merge_cells("A2:L2")
    ws["A2"].value = f"Project: {project.name} | Location: {project.location}"
    ws["A2"].font = Font(size=10, color=COL_SLATE)

    # Header row
    headers = [
        "Material", "Unit", "Planned", "Purchased", "Delivered",
        "Issued", "Expected Stock", "Physical Stock",
        "Unexplained Variance", "Variance %", "Flag",
        "Note",
    ]
    header_row = 4
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=header_row, column=col, value=h)
        cell.font = Font(bold=True, color=COL_WHITE)
        cell.fill = PatternFill("solid", fgColor=COL_SLATE)
        cell.alignment = Alignment(horizontal="center")

    # Data rows
    for i, row in enumerate(rows, header_row + 1):
        ws.cell(row=i, column=1,  value=row["material_name"])
        ws.cell(row=i, column=2,  value=row["unit"])
        ws.cell(row=i, column=3,  value=float(row["planned"]))
        ws.cell(row=i, column=4,  value=float(row["purchased"]))
        ws.cell(row=i, column=5,  value=float(row["delivered"]))
        ws.cell(row=i, column=6,  value=float(row["issued"]))
        ws.cell(row=i, column=7,  value=float(row["expected_stock"]))
        ws.cell(row=i, column=8,  value=float(row["physical_stock"]) if row["physical_stock"] is not None else "Not counted")
        ws.cell(row=i, column=9,  value=float(row["variance"]) if row["variance"] is not None else "N/A")
        ws.cell(row=i, column=10, value=round(row["variance_pct"], 2) if row["variance_pct"] is not None else "N/A")

        flag_cell = ws.cell(row=i, column=11, value=row["flag"])
        flag_cell.fill = FLAG_FILL.get(row["flag"], PatternFill())
        flag_cell.font = Font(color=COL_WHITE, bold=True)
        flag_cell.alignment = Alignment(horizontal="center")

        ws.cell(row=i, column=12,
                value="Unexplained variance: requires physical verification"
                if row["flag"] == "Investigate" else "")

        # Alternate row shading
        if i % 2 == 0:
            for col in range(1, 12):
                c = ws.cell(row=i, column=col)
                if not c.fill or c.fill.fgColor.rgb in ("00000000", COL_WHITE):
                    c.fill = PatternFill("solid", fgColor="EAE8E3")

    # Column widths
    col_widths = [30, 8, 10, 10, 10, 8, 14, 14, 20, 10, 12, 50]
    for col, width in enumerate(col_widths, 1):
        ws.column_dimensions[get_column_letter(col)].width = width

    # Footer
    footer_row = header_row + len(rows) + 2
    ws.cell(row=footer_row, column=1,
            value="All variances require physical verification before any action is taken.")
    ws.cell(row=footer_row, column=1).font = Font(italic=True, color=COL_ORANGE)

    return wb


# ── PDF export ────────────────────────────────────────────────────────────────

def export_variance_pdf(project: Project) -> bytes:
    """Return PDF bytes for the variance report using reportlab."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import (
        SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    )

    rows = compute_variance_report(project)
    buf = BytesIO()

    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "title", parent=styles["Title"],
        textColor=colors.HexColor(f"#{COL_BLUE}"),
    )
    note_style = ParagraphStyle(
        "note", parent=styles["Normal"],
        textColor=colors.HexColor(f"#{COL_ORANGE}"),
        fontSize=8,
        fontName="Helvetica-Oblique",
    )

    story = [
        Paragraph(f"Material Variance Report", title_style),
        Paragraph(f"{project.name} — {project.location}", styles["Normal"]),
        Spacer(1, 0.5 * cm),
    ]

    # Table data
    headers = [
        "Material", "Unit", "Planned", "Purchased", "Delivered",
        "Issued", "Exp.Stock", "Phys.Stock", "Variance", "Var%", "Flag",
    ]
    data = [headers]
    for row in rows:
        data.append([
            row["material_name"],
            row["unit"],
            str(row["planned"]),
            str(row["purchased"]),
            str(row["delivered"]),
            str(row["issued"]),
            str(row["expected_stock"]),
            str(row["physical_stock"]) if row["physical_stock"] is not None else "—",
            str(row["variance"]) if row["variance"] is not None else "—",
            f"{row['variance_pct']:.1f}%" if row["variance_pct"] is not None else "—",
            row["flag"],
        ])

    # Flag colour map for reportlab
    flag_colors = {
        "OK":          colors.HexColor(f"#{COL_GREEN}"),
        "Watch":       colors.HexColor(f"#{COL_ORANGE}"),
        "Investigate": colors.HexColor(f"#{COL_RED}"),
    }

    table = Table(data, repeatRows=1)
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(f"#{COL_SLATE}")),
        ("TEXTCOLOR",  (0, 0), (-1, 0), colors.white),
        ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",   (0, 0), (-1, -1), 8),
        ("GRID",       (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN",      (2, 1), (-1, -1), "RIGHT"),
    ]
    # Colour the flag column per row
    for i, row in enumerate(rows, 1):
        fc = flag_colors.get(row["flag"])
        if fc:
            style_cmds.append(("BACKGROUND", (10, i), (10, i), fc))
            style_cmds.append(("TEXTCOLOR",  (10, i), (10, i), colors.white))
        if i % 2 == 0:
            style_cmds.append(("BACKGROUND", (0, i), (9, i), colors.HexColor("#EAE8E3")))

    table.setStyle(TableStyle(style_cmds))
    story.append(table)
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph(
        "All variances require physical verification before any action is taken.",
        note_style,
    ))

    doc.build(story)
    return buf.getvalue()
