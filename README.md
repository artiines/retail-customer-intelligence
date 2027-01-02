# Retail & Customer Intelligence Analytics Platform

End-to-end retail analytics project built on **real-world UCI Online Retail transactions** (~541,909 raw rows), covering:
- **Python / Polars ETL:** Cleans cancelled invoices (`C...`), missing `CustomerID`s, invalid prices/quantities, and duplicates into a Star Schema.
- **PostgreSQL + Analytical SQL:** Production schema ([sql/schema.sql](sql/schema.sql)) and analytical queries (CTEs, `LAG`, `NTILE`, `DENSE_RANK`, cohort retention, Pareto share) executed locally via DuckDB.
- **Statistical Analysis:** Hypothesis testing (`scipy.stats.mannwhitneyu`), seasonality lift, Pareto 80/20 concentration, and quantified business recommendations in `outputs/REPORT.md`.
- **Excel Financial Reporting:** Multi-sheet workbook (`outputs/Retail_Financial_Report.xlsx`) with live Excel formulas.
- **Power BI Star Schema:** Dimension CSVs in `outputs/powerbi/` + DAX & layout guide in [powerbi/README.md](powerbi/README.md) (re-run `python run_all.py` to regenerate the 34 MB `fact_transactions.csv`).

## Quickstart (Local Runner)
```bash
pip install -r requirements.txt
python run_all.py
```

## License
Code and scripts are released under the [MIT License](LICENSE) © 2027 Artur Sahakyan. The underlying UCI Online Retail dataset remains subject to its original license (CC BY 4.0) and attribution requirements.
