-- 03. Monthly Cohort Retention & Average CLV Progression
WITH first_orders AS (
    SELECT
        customer_id,
        DATE_TRUNC('month', MIN(invoice_date))::DATE AS cohort_month
    FROM fact_transactions
    GROUP BY customer_id
),
activity AS (
    SELECT
        f.customer_id,
        fo.cohort_month,
        DATE_TRUNC('month', f.invoice_date)::DATE AS order_month,
        (
            (EXTRACT(YEAR FROM DATE_TRUNC('month', f.invoice_date)) - EXTRACT(YEAR FROM fo.cohort_month)) * 12
            + (EXTRACT(MONTH FROM DATE_TRUNC('month', f.invoice_date)) - EXTRACT(MONTH FROM fo.cohort_month))
        )::INTEGER AS month_number,
        f.line_revenue
    FROM fact_transactions f
    JOIN first_orders fo ON fo.customer_id = f.customer_id
),
cohort_sizes AS (
    SELECT cohort_month, COUNT(DISTINCT customer_id) AS cohort_customers
    FROM first_orders
    GROUP BY cohort_month
)
SELECT
    SUBSTR(CAST(a.cohort_month AS VARCHAR), 1, 7) AS cohort_month,
    cs.cohort_customers,
    a.month_number,
    COUNT(DISTINCT a.customer_id) AS active_customers,
    ROUND(COUNT(DISTINCT a.customer_id) * 100.0 / cs.cohort_customers, 2) AS retention_pct,
    ROUND(SUM(a.line_revenue), 2) AS cohort_revenue
FROM activity a
JOIN cohort_sizes cs ON cs.cohort_month = a.cohort_month
WHERE a.month_number BETWEEN 0 AND 12
GROUP BY a.cohort_month, cs.cohort_customers, a.month_number
ORDER BY a.cohort_month, a.month_number;
