"""Single-command local runner: ETL -> SQL Analytics -> Statistical Report -> Excel Workbook."""

from __future__ import annotations

from etl.clean_retail import run_etl
from analysis.stats_and_recommendations import generate_report, run_sql_queries
from analysis.build_excel_report import build_excel


def main() -> None:
    print("=== Step 1/4: Polars ETL (UCI Online Retail) ===")
    run_etl()

    print("\n=== Step 2/4: Analytical SQL (PostgreSQL-compatible via DuckDB) ===")
    sql_results = run_sql_queries()

    print("\n=== Step 3/4: Statistical Analysis & Business Report ===")
    generate_report(sql_results)

    print("\n=== Step 4/4: Excel Financial Report ===")
    build_excel()

    print("\nAll outputs generated under outputs/ (REPORT.md, Retail_Financial_Report.xlsx, powerbi/*.csv).")


if __name__ == "__main__":
    main()
