-- 04. Product Pareto (Top 25 Revenue Drivers) & Cumulative Share
WITH product_sales AS (
    SELECT
        p.stock_code,
        p.product_name,
        SUM(f.quantity) AS units_sold,
        COUNT(DISTINCT f.invoice_no) AS order_count,
        ROUND(SUM(f.line_revenue), 2) AS total_revenue
    FROM fact_transactions f
    JOIN dim_products p ON p.stock_code = f.stock_code
    GROUP BY p.stock_code, p.product_name
),
ranked AS (
    SELECT
        *,
        DENSE_RANK() OVER (ORDER BY total_revenue DESC) AS revenue_rank,
        ROUND(total_revenue * 100.0 / SUM(total_revenue) OVER (), 3) AS revenue_share_pct,
        ROUND(
            SUM(total_revenue) OVER (ORDER BY total_revenue DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
            * 100.0 / SUM(total_revenue) OVER (),
            2
        ) AS cumulative_revenue_pct
    FROM product_sales
)
SELECT *
FROM ranked
WHERE revenue_rank <= 25
ORDER BY revenue_rank;
