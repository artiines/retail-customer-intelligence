-- 01. Monthly Revenue Trends, AOV, MoM Growth, and Cumulative Revenue
WITH monthly_metrics AS (
    SELECT
        year_month,
        COUNT(DISTINCT invoice_no) AS total_orders,
        COUNT(DISTINCT customer_id) AS active_customers,
        SUM(quantity) AS units_sold,
        ROUND(SUM(line_revenue), 2) AS total_revenue,
        ROUND(SUM(line_revenue) / NULLIF(COUNT(DISTINCT invoice_no), 0), 2) AS avg_order_value
    FROM fact_transactions
    GROUP BY year_month
)
SELECT
    year_month,
    total_orders,
    active_customers,
    units_sold,
    total_revenue,
    avg_order_value,
    ROUND(
        (total_revenue - LAG(total_revenue) OVER (ORDER BY year_month))
        / NULLIF(LAG(total_revenue) OVER (ORDER BY year_month), 0) * 100.0,
        2
    ) AS mom_growth_pct,
    ROUND(SUM(total_revenue) OVER (ORDER BY year_month), 2) AS cumulative_revenue
FROM monthly_metrics
ORDER BY year_month;
