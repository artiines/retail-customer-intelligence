# Retail & Customer Intelligence Analytics Platform

End-to-end retail analytics built on **541,909 raw UCI Online Retail transactions** (`392,690` clean rows after Polars ETL), covering star-schema SQL modeling, statistical testing, live-formula Excel reporting, and a Power BI guide.

## Verified Findings (`outputs/REPORT.md`)

| Metric / Test | Verified Result |
| --- | --- |
| **Net revenue analyzed** | `$8,886,657.04` across `18,532` orders and `4,338` unique customers |
| **Average order value (AOV)** | `$479.53` |
| **Repeat purchase share** | **65.6%** of customers ordered 2+ times, driving **93.1%** of revenue |
| **Mann-Whitney U test (repeat vs. one-time AOV)** | Median `$303.65` vs. `$255.91` (`U = 13,670,828`, `p = 1.60e-06`) |
| **Q4 seasonality (Oct–Nov vs. Jan–Sep)** | Peak `2011-11` (`$1,155,668.61`), avg **+75.8%** above Jan–Sep baseline |
| **Pareto product concentration** | **776 SKUs** (`21.2%` of `3,665`) drive **80%** of total revenue |
| **RFM segments** | `980` Champions (`22.59%`, `$5,798,569`) · `602` At Risk (`$820,687` historical) |
| **Geographic concentration** | United Kingdom accounts for **82.0%** of revenue |

## Data Cleaning Audit (Polars ETL)

| Pipeline Stage | Row Count |
| --- | ---: |
| Raw UCI Transactions | `541,909` |
| Cancelled Invoices (`C...`) Removed | `-9,288` |
| Missing `CustomerID` Removed | `-134,697` |
| Invalid Quantity / Price Removed | `-2,517` |
| Exact Duplicates Removed | `-5,194` |
| **Final Clean Sales Rows** | **`392,690`** |

*Audit note: in the committed `outputs/REPORT.md` snapshot, `2,477` rows overlapped between missing `CustomerID` and invalid quantity/price (fixed in `etl/clean_retail.py` to count sequentially: `541,909 − 9,288 − 134,697 − 40 − 5,194 = 392,690`).*

## Architecture & Outputs

- **Python / Polars ETL:** [etl/clean_retail.py](etl/clean_retail.py) builds the star schema cleanly.
- **PostgreSQL + Analytical SQL:** [sql/schema.sql](sql/schema.sql) and 4 analytical SQL queries (`revenue_trends`, `rfm_segmentation`, `cohort_retention_clv`, `product_profitability_seasonality`) executed via DuckDB, with exported CSVs in `outputs/sql_results/`.
- **Statistical Analysis:** [analysis/stats_and_recommendations.py](analysis/stats_and_recommendations.py) runs Mann-Whitney U, seasonality lift, Pareto 80/20, and writes [outputs/REPORT.md](outputs/REPORT.md).
- **Excel Financial Reporting:** [outputs/Retail_Financial_Report.xlsx](outputs/Retail_Financial_Report.xlsx) with live formulas.
- **Power BI Star Schema:** Dimension CSVs in `outputs/powerbi/` + DAX & layout guide in [powerbi/README.md](powerbi/README.md) (re-run `python run_all.py` to regenerate the 34 MB `fact_transactions.csv`).

## Quickstart & Tests

```bash
pip install -r requirements.txt
python run_all.py

# Verify committed analytical artifacts offline
python -m unittest discover -s tests -v
```

## License

Code and scripts are released under the [MIT License](LICENSE) © 2027 Artur Sahakyan. The underlying UCI Online Retail dataset remains subject to its original license (CC BY 4.0) and attribution requirements.
