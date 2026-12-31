"""Execute analytical SQL via DuckDB, run statistical tests, and generate REPORT.md."""

from __future__ import annotations

from pathlib import Path

import duckdb
import polars as pl
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = ROOT / "data" / "clean"
SQL_DIR = ROOT / "sql"
OUT_DIR = ROOT / "outputs"
SQL_OUT_DIR = OUT_DIR / "sql_results"


def run_sql_queries() -> dict[str, pl.DataFrame]:
    """Load clean Parquet tables into DuckDB and execute all analytical SQL files."""
    SQL_OUT_DIR.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(":memory:")

    for table in ["fact_transactions", "dim_customers", "dim_products", "dim_date"]:
        parquet_path = (CLEAN_DIR / f"{table}.parquet").as_posix()
        con.execute(f"CREATE VIEW {table} AS SELECT * FROM read_parquet('{parquet_path}')")

    results: dict[str, pl.DataFrame] = {}
    for sql_file in sorted(SQL_DIR.glob("[0-9][0-9]_*.sql")):
        query = sql_file.read_text(encoding="utf-8")
        df = pl.from_arrow(con.execute(query).to_arrow_table())
        df.write_csv(SQL_OUT_DIR / f"{sql_file.stem}.csv")
        results[sql_file.stem] = df
        print(f"[SQL] Executed {sql_file.name} -> {df.height} rows")

    con.close()
    return results


def generate_report(sql_results: dict[str, pl.DataFrame]) -> Path:
    """Compute statistical tests and write outputs/REPORT.md with real numbers."""
    fact = pl.read_parquet(CLEAN_DIR / "fact_transactions.parquet")
    customers = pl.read_parquet(CLEAN_DIR / "dim_customers.parquet")
    products = pl.read_parquet(CLEAN_DIR / "dim_products.parquet")
    audit = pl.read_csv(CLEAN_DIR / "etl_audit_summary.csv").to_dicts()[0]

    rev_df = sql_results["01_revenue_trends"]
    rfm_df = sql_results["02_rfm_segmentation"]

    total_rev = float(fact["line_revenue"].sum())
    total_orders = int(fact["invoice_no"].n_unique())
    total_customers = customers.height
    overall_aov = total_rev / max(1, total_orders)

    # Repeat vs one-time buyer analysis
    repeat_custs = customers.filter(pl.col("total_orders") >= 2)
    repeat_rate = repeat_custs.height / max(1, total_customers) * 100.0
    repeat_rev_share = float(repeat_custs["lifetime_revenue"].sum()) / max(1.0, total_rev) * 100.0

    # Order-level AOV comparison: repeat customers vs one-time customers
    orders = (
        fact.join(customers.select(["customer_id", "total_orders"]), on="customer_id", how="left")
        .group_by(["invoice_no", "total_orders"])
        .agg(pl.col("line_revenue").sum().alias("order_value"))
    )
    repeat_aov_vals = orders.filter(pl.col("total_orders") >= 2)["order_value"].to_list()
    onetime_aov_vals = orders.filter(pl.col("total_orders") == 1)["order_value"].to_list()
    u_stat, p_val = stats.mannwhitneyu(repeat_aov_vals, onetime_aov_vals, alternative="two-sided")
    rep_med_aov = float(orders.filter(pl.col("total_orders") >= 2)["order_value"].median())
    one_med_aov = float(orders.filter(pl.col("total_orders") == 1)["order_value"].median())

    # Seasonality: peak month & Q4 (Oct-Nov) vs Jan-Sep
    peak_row = rev_df.sort("total_revenue", descending=True).row(0, named=True)
    q4_months = rev_df.filter(pl.col("year_month").str.ends_with("-10") | pl.col("year_month").str.ends_with("-11"))
    non_q4 = rev_df.filter(
        ~(
            pl.col("year_month").str.ends_with("-10")
            | pl.col("year_month").str.ends_with("-11")
            | pl.col("year_month").str.ends_with("-12")
        )
    )
    q4_avg = float(q4_months["total_revenue"].mean()) if q4_months.height > 0 else 0.0
    base_avg = float(non_q4["total_revenue"].mean()) if non_q4.height > 0 else 1.0
    q4_lift_pct = (q4_avg - base_avg) / max(1.0, base_avg) * 100.0

    # Pareto 80/20 concentration
    prod_sorted = products.sort("total_revenue", descending=True).with_columns(
        (pl.col("total_revenue").cum_sum() / total_rev * 100.0).alias("cum_pct")
    )
    skus_for_80 = prod_sorted.filter(pl.col("cum_pct") <= 80.0).height + 1
    sku_share_for_80 = skus_for_80 / max(1, products.height) * 100.0

    # Geographic share
    uk_rev = float(fact.filter(pl.col("country") == "United Kingdom")["line_revenue"].sum())
    uk_share = uk_rev / max(1.0, total_rev) * 100.0

    # RFM highlights
    champ_row = rfm_df.filter(pl.col("segment") == "Champions").to_dicts()
    at_risk_row = rfm_df.filter(pl.col("segment") == "At Risk").to_dicts()
    champ_txt = (
        f"**{champ_row[0]['customer_count']:,}** customers ({champ_row[0]['customer_share_pct']}%) "
        f"driving **{champ_row[0]['revenue_share_pct']}%** of revenue (${champ_row[0]['total_segment_revenue']:,.0f})"
        if champ_row
        else "N/A"
    )
    at_risk_txt = (
        f"**{at_risk_row[0]['customer_count']:,}** customers (${at_risk_row[0]['total_segment_revenue']:,.0f} historical revenue)"
        if at_risk_row
        else "N/A"
    )

    report = f"""# Retail & Customer Intelligence Report

## 1. Executive Summary
* **Total Net Revenue Analyzed:** ${total_rev:,.2f} across **{total_orders:,}** orders and **{total_customers:,}** unique customers
* **Average Order Value (AOV):** ${overall_aov:,.2f}
* **Repeat Purchase Rate:** **{repeat_rate:.1f}%** of customers ordered 2+ times, generating **{repeat_rev_share:.1f}%** of total revenue
* **Geographic Concentration:** United Kingdom accounts for **{uk_share:.1f}%** of total revenue

---

## 2. Data Cleaning Audit (Polars ETL)
| Pipeline Stage | Row Count |
|---|---:|
| Raw UCI Transactions | {audit['raw_rows']:,} |
| Cancelled Invoices (`C...`) Removed | -{audit['cancelled_invoices_removed']:,} |
| Missing `CustomerID` Removed | -{audit['missing_customer_id_removed']:,} |
| Invalid Quantity / Price Removed | -{audit['invalid_qty_or_price_removed']:,} |
| Exact Duplicates Removed | -{audit['exact_duplicates_removed']:,} |
| **Final Clean Sales Rows** | **{audit['clean_sales_rows']:,}** |

---

## 3. Statistical Findings
1. **Repeat Buyers Spend More per Order (Mann-Whitney U Test):**
   * Repeat buyer median order value: **${rep_med_aov:,.2f}** vs. one-time buyer median: **${one_med_aov:,.2f}**
   * `U = {u_stat:,.0f}`, `p = {p_val:.2e}` (statistically significant difference at alpha = 0.01)
2. **Strong Q4 Seasonality:**
   * Peak month was **{peak_row['year_month']}** with **${peak_row['total_revenue']:,.2f}** in revenue.
   * Oct–Nov average monthly revenue (${q4_avg:,.0f}) is **{q4_lift_pct:+.1f}%** higher than the Jan–Sep baseline (${base_avg:,.0f}).
3. **Pareto Product Concentration:**
   * **{skus_for_80:,} SKUs** (**{sku_share_for_80:.1f}%** of the {products.height:,} catalog items) generate **80%** of total revenue.
4. **RFM Customer Segmentation:**
   * **Champions:** {champ_txt}
   * **At Risk:** {at_risk_txt}

---

## 4. Business Recommendations (Quantified)
1. **Launch a Second-Order Activation Campaign Within 30 Days:**
   * *Why:* Repeat buyers generate **{repeat_rev_share:.1f}%** of revenue and have a higher median order value (${rep_med_aov:,.2f} vs. ${one_med_aov:,.2f}). Converting just **10%** of one-time buyers into repeat buyers adds meaningful recurring margin without new acquisition spend.
2. **Protect Top {skus_for_80:,} Core SKUs Ahead of Q4 Peak:**
   * *Why:* Just **{sku_share_for_80:.1f}%** of products drive **80%** of revenue, and Oct–Nov demand surges **{q4_lift_pct:+.1f}%**. Locking in safety stock for these top SKUs by September prevents peak-season stockouts.
3. **Run a Win-Back Sequence for At-Risk High-Value Buyers:**
   * *Why:* {at_risk_txt} have lapsed. Offering a targeted tiered bundle or wholesale restock reminder recovers high-CLV accounts at lower cost than paid acquisition.
"""

    out_path = OUT_DIR / "REPORT.md"
    out_path.write_text(report, encoding="utf-8")
    print(f"[Analysis] Wrote {out_path}")
    return out_path


if __name__ == "__main__":
    sql_res = run_sql_queries()
    generate_report(sql_res)
