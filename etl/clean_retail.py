"""Download/load real-world UCI Online Retail transactions and build a clean Star Schema with Polars."""

from __future__ import annotations

import datetime as dt
import io
import zipfile
from pathlib import Path

import polars as pl
import requests

UCI_URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
RAW_DIR = DATA_DIR / "raw"
CLEAN_DIR = DATA_DIR / "clean"
PBI_DIR = Path(__file__).resolve().parent.parent / "outputs" / "powerbi"


def download_uci_retail(raw_xlsx_path: Path) -> Path:
    """Download and extract the UCI Online Retail Excel dataset if not already cached."""
    if raw_xlsx_path.exists():
        print(f"[ETL] Using cached raw dataset: {raw_xlsx_path}")
        return raw_xlsx_path

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    print(f"[ETL] Downloading UCI Online Retail dataset from {UCI_URL} ...")
    resp = requests.get(UCI_URL, timeout=60)
    resp.raise_for_status()

    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        xlsx_names = [n for n in zf.namelist() if n.lower().endswith(".xlsx")]
        if not xlsx_names:
            raise RuntimeError("No .xlsx file found inside UCI Online Retail archive.")
        with zf.open(xlsx_names[0]) as src, open(raw_xlsx_path, "wb") as dst:
            dst.write(src.read())

    print(f"[ETL] Extracted raw dataset to {raw_xlsx_path}")
    return raw_xlsx_path


def run_etl() -> dict[str, int]:
    """Clean raw retail transactions and export Star Schema Parquet + Power BI CSVs."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    PBI_DIR.mkdir(parents=True, exist_ok=True)

    raw_xlsx = download_uci_retail(RAW_DIR / "Online Retail.xlsx")

    # Read via pandas+openpyxl -> Polars for reliable Excel datetime/string handling
    import pandas as pd

    print("[ETL] Reading Excel workbook (this takes ~10-20s for ~541k rows)...")
    pdf = pd.read_excel(
        raw_xlsx,
        dtype={
            "InvoiceNo": str,
            "StockCode": str,
            "Description": str,
            "Country": str,
        },
    )
    raw_df = pl.from_pandas(pdf)
    raw_count = raw_df.height

    # Normalize column types and trim strings
    df = raw_df.with_columns(
        pl.col("InvoiceNo").cast(pl.Utf8).str.strip_chars().alias("invoice_no"),
        pl.col("StockCode").cast(pl.Utf8).str.strip_chars().alias("stock_code"),
        pl.col("Description").cast(pl.Utf8).str.strip_chars().fill_null("Unknown").alias("description"),
        pl.col("Quantity").cast(pl.Int64, strict=False).alias("quantity"),
        pl.col("InvoiceDate").cast(pl.Datetime, strict=False).alias("invoice_ts"),
        pl.col("UnitPrice").cast(pl.Float64, strict=False).alias("unit_price"),
        pl.col("CustomerID").cast(pl.Int64, strict=False).alias("customer_id"),
        pl.col("Country").cast(pl.Utf8).str.strip_chars().fill_null("Unspecified").alias("country"),
    )

    # Track audit counts
    cancelled_df = df.filter(pl.col("invoice_no").str.starts_with("C"))
    cancelled_count = cancelled_df.height

    non_cancelled = df.filter(~pl.col("invoice_no").str.starts_with("C"))
    missing_cust_count = non_cancelled.filter(pl.col("customer_id").is_null()).height
    with_cust = non_cancelled.filter(pl.col("customer_id").is_not_null())
    invalid_qty_price_count = with_cust.filter(
        (pl.col("quantity") <= 0) | (pl.col("unit_price") <= 0) | pl.col("invoice_ts").is_null()
    ).height

    # Clean valid sales transactions
    clean_pre_dedup = with_cust.filter(
        (pl.col("quantity") > 0)
        & (pl.col("unit_price") > 0)
        & pl.col("invoice_ts").is_not_null()
    )
    before_dedup = clean_pre_dedup.height

    clean_df = clean_pre_dedup.unique(
        subset=["invoice_no", "stock_code", "quantity", "invoice_ts", "unit_price", "customer_id"],
        keep="first",
    ).with_columns(
        (pl.col("quantity") * pl.col("unit_price")).round(2).alias("line_revenue"),
        pl.col("invoice_ts").dt.date().alias("invoice_date"),
        pl.col("invoice_ts").dt.strftime("%Y-%m").alias("year_month"),
    )
    dedup_removed = before_dedup - clean_df.height

    # Build Star Schema tables
    fact_transactions = clean_df.select(
        "invoice_no",
        "stock_code",
        "customer_id",
        "invoice_date",
        "invoice_ts",
        "year_month",
        "quantity",
        "unit_price",
        "line_revenue",
        "country",
    )

    dim_customers = (
        clean_df.group_by("customer_id")
        .agg(
            pl.col("country").mode().first().alias("primary_country"),
            pl.col("invoice_date").min().alias("first_purchase_date"),
            pl.col("invoice_date").max().alias("last_purchase_date"),
            pl.col("invoice_no").n_unique().alias("total_orders"),
            pl.col("line_revenue").sum().round(2).alias("lifetime_revenue"),
        )
        .sort("customer_id")
    )

    dim_products = (
        clean_df.group_by("stock_code")
        .agg(
            pl.col("description").mode().first().alias("product_name"),
            pl.col("unit_price").median().round(2).alias("median_unit_price"),
            pl.col("quantity").sum().alias("total_units_sold"),
            pl.col("line_revenue").sum().round(2).alias("total_revenue"),
        )
        .sort("total_revenue", descending=True)
    )

    min_d = clean_df["invoice_date"].min()
    max_d = clean_df["invoice_date"].max()
    date_series = pl.date_range(min_d, max_d, interval="1d", eager=True)
    dim_date = pl.DataFrame({"date": date_series}).with_columns(
        pl.col("date").dt.year().alias("year"),
        pl.col("date").dt.quarter().alias("quarter"),
        pl.col("date").dt.month().alias("month"),
        pl.col("date").dt.strftime("%Y-%m").alias("year_month"),
        pl.col("date").dt.strftime("%b %Y").alias("month_label"),
        pl.col("date").dt.weekday().alias("day_of_week"),
        (pl.col("date").dt.weekday() >= 6).alias("is_weekend"),
    )

    # Save Parquet (for DuckDB/Python) and CSV (for Power BI & PostgreSQL COPY)
    for name, frame in [
        ("fact_transactions", fact_transactions),
        ("dim_customers", dim_customers),
        ("dim_products", dim_products),
        ("dim_date", dim_date),
    ]:
        frame.write_parquet(CLEAN_DIR / f"{name}.parquet")
        frame.write_csv(PBI_DIR / f"{name}.csv")

    audit = {
        "raw_rows": raw_count,
        "cancelled_invoices_removed": cancelled_count,
        "missing_customer_id_removed": missing_cust_count,
        "invalid_qty_or_price_removed": invalid_qty_price_count,
        "exact_duplicates_removed": dedup_removed,
        "clean_sales_rows": fact_transactions.height,
        "unique_customers": dim_customers.height,
        "unique_products": dim_products.height,
    }
    pl.DataFrame([audit]).write_csv(CLEAN_DIR / "etl_audit_summary.csv")
    print(f"[ETL] Complete! Clean rows: {fact_transactions.height:,} | Customers: {dim_customers.height:,} | Products: {dim_products.height:,}")
    return audit


if __name__ == "__main__":
    run_etl()
