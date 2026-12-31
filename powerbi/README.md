# Power BI Dashboard Setup Guide

After running `python run_all.py`, load the 4 Star Schema CSVs from `outputs/powerbi/` into **Power BI Desktop**:

1. **Get Data -> Text/CSV:** Load:
   * `fact_transactions.csv`
   * `dim_customers.csv`
   * `dim_products.csv`
   * `dim_date.csv`
2. **Model View (Star Schema Relationships):**
   * `fact_transactions[customer_id]` -> `dim_customers[customer_id]` (*Many-to-One*)
   * `fact_transactions[stock_code]` -> `dim_products[stock_code]` (*Many-to-One*)
   * `fact_transactions[invoice_date]` -> `dim_date[date]` (*Many-to-One*)
3. **Core DAX Measures:**
   ```dax
   Total Revenue = SUM(fact_transactions[line_revenue])
   Total Orders = DISTINCTCOUNT(fact_transactions[invoice_no])
   AOV = DIVIDE([Total Revenue], [Total Orders])
   Repeat Customers = CALCULATE(COUNTROWS(dim_customers), dim_customers[total_orders] >= 2)
   Repeat Purchase Rate = DIVIDE([Repeat Customers], COUNTROWS(dim_customers))
   ```
4. **Recommended 3-Page Layout:**
   * **Page 1 — Executive Overview:** KPI cards (`Total Revenue`, `Total Orders`, `AOV`, `Repeat Purchase Rate`), Monthly Revenue Line Chart, Country Map/Bar Chart.
   * **Page 2 — Customer RFM & Cohorts:** Segment Revenue Share Bar Chart, Cohort Retention Matrix (`sql_results/03_cohort_retention_clv.csv`).
   * **Page 3 — Product Profitability:** Top 25 SKUs Pareto Chart (`sql_results/04_product_profitability_seasonality.csv`) with Country & Quarter slicers.
