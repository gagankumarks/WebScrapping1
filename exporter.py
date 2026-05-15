"""
exporter.py – Export products to Excel (.xlsx)
"""

import os
import openpyxl
from openpyxl.styles import (
    PatternFill, Font, Alignment, Border, Side
)
from datetime import datetime
from models import Product


EXPORT_DIR = os.path.join(os.path.dirname(__file__), "exports")


def _ensure_export_dir():
    os.makedirs(EXPORT_DIR, exist_ok=True)


def export_to_excel(products: list[Product]) -> str:
    """Export a list of Product ORM objects to a styled Excel file.
    Returns the absolute file path."""
    _ensure_export_dir()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename  = f"products_{timestamp}.xlsx"
    filepath  = os.path.join(EXPORT_DIR, filename)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Products"

    # ── styles ──────────────────────────────────────────────
    header_fill  = PatternFill("solid", fgColor="1E3A5F")
    header_font  = Font(bold=True, color="FFFFFF", size=11)
    alt_fill     = PatternFill("solid", fgColor="EAF0FB")
    normal_fill  = PatternFill("solid", fgColor="FFFFFF")
    center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left_align   = Alignment(horizontal="left",   vertical="center", wrap_text=True)
    thin_border  = Border(
        left=Side(style="thin", color="CCCCCC"),
        right=Side(style="thin", color="CCCCCC"),
        top=Side(style="thin", color="CCCCCC"),
        bottom=Side(style="thin", color="CCCCCC"),
    )

    # ── header row ──────────────────────────────────────────
    columns = ["#", "Title", "Price", "Rating", "Reviews",
               "Category", "Description", "Source Site", "Scraped At", "URL"]
    col_widths = [5, 45, 12, 10, 10, 18, 55, 20, 18, 35]

    ws.row_dimensions[1].height = 28
    for col_idx, (col_name, width) in enumerate(zip(columns, col_widths), start=1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.fill      = header_fill
        cell.font      = header_font
        cell.alignment = center_align
        cell.border    = thin_border
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = width

    # ── data rows ───────────────────────────────────────────
    for row_idx, product in enumerate(products, start=2):
        fill = alt_fill if row_idx % 2 == 0 else normal_fill
        ws.row_dimensions[row_idx].height = 50

        row_data = [
            row_idx - 1,
            product.title,
            product.price,
            product.rating,
            product.reviews,
            product.category,
            (product.description or "")[:300],
            product.source_site,
            product.scraped_at.strftime("%Y-%m-%d %H:%M") if product.scraped_at else "",
            product.product_url,
        ]

        for col_idx, value in enumerate(row_data, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.fill   = fill
            cell.border = thin_border
            cell.alignment = center_align if col_idx in (1, 3, 4, 5) else left_align

    # ── freeze header ────────────────────────────────────────
    ws.freeze_panes = "A2"

    # ── auto-filter ──────────────────────────────────────────
    ws.auto_filter.ref = ws.dimensions

    wb.save(filepath)
    return filepath
