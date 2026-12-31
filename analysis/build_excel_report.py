"""Build a formatted multi-sheet Excel financial report with formulas using openpyxl."""

from __future__ import annotations

from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
import polars as pl

ROOT = Path(__file__).resolve().parent.parent
SQL_OUT_DIR = ROOT / "outputs" / "sql_results"
CLEAN_DIR = ROOT / "data" / "clean"
XLSX_OUT = ROOT / "outputs" / "Retail_Financial_Report.xlsx"

HEADER_FILL = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
TITLE_FONT = Font(bold=True, size=14, color="0F172A")
BOLD_FONT = Font(bold=True)


def _style_header(ws, row_idx: int, col_count: int) -> None:
    for c in range(1, col_count + 1):
        cell = ws.cell(row=row_idx, column=c)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")


def _autofit(ws) -> None:
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            val = "" if cell.value is None else str(cell.value)
            if val.startswith("="):
                val = "$1,234,567.89"
            max_len = max(max_len, len(val))
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 12), 42)


def build_excel() -> Path:
    wb = openpyxl.Workbook()

    rev_df = pl.read_csv(SQL_OUT_DIR / "01_revenue_trends.csv")
    rfm_df = pl.read_csv(SQL_OUT_DIR / "02_rfm_segmentation.csv")
    prod_df = pl.read_csv(SQL_OUT_DIR / "04_product_profitability_seasonality.csv")
    audit = pl.read_csv(CLEAN_DIR / "etl_audit_summary.csv").to_dicts()[0]

    # 1. Executive Summary
    ws_exec = wb.active
    ws_exec.title = "Executive Summary"
    ws_exec["A1"] = "Retail & Customer Intelligence — Financial Summary"
    ws_exec["A1"].font = TITLE_FONT

    ws_exec["A3"] = "Key Financial Metric"
    ws_exec["B3"] = "Value"
    _style_header(ws_exec, 3, 2)

    rev_rows = rev_df.height
    exec_rows = [
        ("Total Net Revenue ($)", f"='Monthly Revenue'!E{rev_rows + 2}"),
        ("Total Orders", f"='Monthly Revenue'!B{rev_rows + 2}"),
        ("Total Units Sold", f"='Monthly Revenue'!D{rev_rows + 2}"),
        ("Average Monthly Revenue ($)", f"=AVERAGE('Monthly Revenue'!E2:E{rev_rows + 1})"),
        ("Unique Clean Customers", audit["unique_customers"]),
        ("Unique Clean SKUs", audit["unique_products"]),
        ("Raw Rows Processed", audit["raw_rows"]),
        ("Clean Sales Rows", audit["clean_sales_rows"]),
    ]
    for idx, (label, val) in enumerate(exec_rows, start=4):
        ws_exec.cell(row=idx, column=1, value=label).font = BOLD_FONT
        c = ws_exec.cell(row=idx, column=2, value=val)
        if "($)" in label:
            c.number_format = "$#,##0.00"
        else:
            c.number_format = "#,##0"
    _autofit(ws_exec)

    # 2. Monthly Revenue
    ws_rev = wb.create_sheet("Monthly Revenue")
    headers_rev = [
        "Year-Month",
        "Total Orders",
        "Active Customers",
        "Units Sold",
        "Total Revenue ($)",
        "AOV ($)",
        "MoM Growth (%)",
        "Cumulative Revenue ($)",
    ]
    ws_rev.append(headers_rev)
    _style_header(ws_rev, 1, len(headers_rev))

    for row in rev_df.iter_rows(named=True):
        ws_rev.append(
            [
                row["year_month"],
                row["total_orders"],
                row["active_customers"],
                row["units_sold"],
                row["total_revenue"],
                row["avg_order_value"],
                row["mom_growth_pct"],
                row["cumulative_revenue"],
            ]
        )

    total_row = rev_rows + 2
    ws_rev.cell(row=total_row, column=1, value="TOTAL / AVG").font = BOLD_FONT
    ws_rev.cell(row=total_row, column=2, value=f"=SUM(B2:B{rev_rows + 1})").font = BOLD_FONT
    ws_rev.cell(row=total_row, column=4, value=f"=SUM(D2:D{rev_rows + 1})").font = BOLD_FONT
    ws_rev.cell(row=total_row, column=5, value=f"=SUM(E2:E{rev_rows + 1})").font = BOLD_FONT
    ws_rev.cell(row=total_row, column=6, value=f"=AVERAGE(F2:F{rev_rows + 1})").font = BOLD_FONT

    for r in range(2, total_row + 1):
        ws_rev.cell(row=r, column=2).number_format = "#,##0"
        ws_rev.cell(row=r, column=3).number_format = "#,##0"
        ws_rev.cell(row=r, column=4).number_format = "#,##0"
        ws_rev.cell(row=r, column=5).number_format = "$#,##0.00"
        ws_rev.cell(row=r, column=6).number_format = "$#,##0.00"
        ws_rev.cell(row=r, column=7).number_format = "0.00"
        ws_rev.cell(row=r, column=8).number_format = "$#,##0.00"
    _autofit(ws_rev)

    # 3. RFM Segments
    ws_rfm = wb.create_sheet("RFM Segments")
    headers_rfm = [
        "Segment",
        "Customers",
        "Customer Share (%)",
        "Avg Recency (Days)",
        "Avg Orders",
        "Avg CLV ($)",
        "Total Revenue ($)",
        "Revenue Share (%)",
    ]
    ws_rfm.append(headers_rfm)
    _style_header(ws_rfm, 1, len(headers_rfm))
    for row in rfm_df.iter_rows(named=True):
        ws_rfm.append(
            [
                row["segment"],
                row["customer_count"],
                row["customer_share_pct"],
                row["avg_recency_days"],
                row["avg_orders"],
                row["avg_clv"],
                row["total_segment_revenue"],
                row["revenue_share_pct"],
            ]
        )
    for r in range(2, rfm_df.height + 2):
        ws_rfm.cell(row=r, column=2).number_format = "#,##0"
        ws_rfm.cell(row=r, column=6).number_format = "$#,##0.00"
        ws_rfm.cell(row=r, column=7).number_format = "$#,##0.00"
    _autofit(ws_rfm)

    # 4. Top 25 Products
    ws_prod = wb.create_sheet("Top 25 Products")
    headers_prod = [
        "Rank",
        "Stock Code",
        "Product Name",
        "Units Sold",
        "Orders",
        "Total Revenue ($)",
        "Revenue Share (%)",
        "Cumulative Share (%)",
    ]
    ws_prod.append(headers_prod)
    _style_header(ws_prod, 1, len(headers_prod))
    for row in prod_df.iter_rows(named=True):
        ws_prod.append(
            [
                row["revenue_rank"],
                row["stock_code"],
                row["product_name"],
                row["units_sold"],
                row["order_count"],
                row["total_revenue"],
                row["revenue_share_pct"],
                row["cumulative_revenue_pct"],
            ]
        )
    for r in range(2, prod_df.height + 2):
        ws_prod.cell(row=r, column=4).number_format = "#,##0"
        ws_prod.cell(row=r, column=5).number_format = "#,##0"
        ws_prod.cell(row=r, column=6).number_format = "$#,##0.00"
    _autofit(ws_prod)

    XLSX_OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(XLSX_OUT)
    print(f"[Excel] Wrote {XLSX_OUT}")
    return XLSX_OUT


if __name__ == "__main__":
    build_excel()
