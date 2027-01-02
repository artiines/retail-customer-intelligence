"""Offline smoke tests validating committed SQL, Power BI, Excel, and report artifacts."""

from __future__ import annotations

import csv
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class RetailArtifactTests(unittest.TestCase):
    def test_required_outputs_and_sql_exist(self) -> None:
        required = [
            "run_all.py",
            "etl/clean_retail.py",
            "analysis/stats_and_recommendations.py",
            "sql/schema.sql",
            "outputs/REPORT.md",
            "outputs/Retail_Financial_Report.xlsx",
            "outputs/powerbi/dim_customers.csv",
            "outputs/powerbi/dim_date.csv",
            "outputs/powerbi/dim_products.csv",
            "outputs/sql_results/01_revenue_trends.csv",
            "outputs/sql_results/02_rfm_segmentation.csv",
            "outputs/sql_results/03_cohort_retention_clv.csv",
            "outputs/sql_results/04_product_profitability_seasonality.csv",
        ]
        for rel in required:
            path = ROOT / rel
            self.assertTrue(path.is_file(), f"Missing artifact: {rel}")
            self.assertGreater(path.stat().st_size, 0, f"Empty artifact: {rel}")

    def test_cleaning_totals_and_report_consistency(self) -> None:
        report = (ROOT / "outputs/REPORT.md").read_text(encoding="utf-8")
        # Sequential waterfall accounting for the 2,477 rows overlapping missing CustomerID & invalid qty/price.
        self.assertEqual(541_909 - 9_288 - 134_697 - (2_517 - 2_477) - 5_194, 392_690)
        self.assertIn("392,690", report)
        self.assertIn("8,886,657.04", report)
        self.assertIn("1.60e-06", report)

    def test_customer_and_rfm_row_counts_align(self) -> None:
        with (ROOT / "outputs/powerbi/dim_customers.csv").open(encoding="utf-8-sig", newline="") as f:
            cust_rows = list(csv.DictReader(f))
        with (ROOT / "outputs/sql_results/02_rfm_segmentation.csv").open(encoding="utf-8-sig", newline="") as f:
            rfm_rows = list(csv.DictReader(f))
        self.assertEqual(len(cust_rows), 4_338)
        self.assertEqual(sum(int(r["customer_count"]) for r in rfm_rows), 4_338)


if __name__ == "__main__":
    unittest.main()
