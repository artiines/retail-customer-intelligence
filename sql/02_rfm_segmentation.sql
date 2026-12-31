-- 02. Customer RFM Segmentation (Recency, Frequency, Monetary)
WITH ref_date AS (
    SELECT MAX(invoice_date) AS max_date FROM fact_transactions
),
customer_rfm AS (
    SELECT
        f.customer_id,
        MAX(c.primary_country) AS country,
        CAST((SELECT max_date FROM ref_date) - MAX(f.invoice_date) AS INTEGER) AS recency_days,
        COUNT(DISTINCT f.invoice_no) AS frequency,
        ROUND(SUM(f.line_revenue), 2) AS monetary
    FROM fact_transactions f
    JOIN dim_customers c ON c.customer_id = f.customer_id
    GROUP BY f.customer_id
),
rfm_scores AS (
    SELECT
        *,
        NTILE(5) OVER (ORDER BY recency_days DESC) AS r_score,
        NTILE(5) OVER (ORDER BY frequency ASC) AS f_score,
        NTILE(5) OVER (ORDER BY monetary ASC) AS m_score
    FROM customer_rfm
),
segmented AS (
    SELECT
        *,
        CASE
            WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
            WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal Customers'
            WHEN r_score >= 4 AND f_score <= 2 THEN 'New / Promising'
            WHEN r_score <= 2 AND f_score >= 3 THEN 'At Risk'
            ELSE 'Hibernating'
        END AS segment
    FROM rfm_scores
)
SELECT
    segment,
    COUNT(*) AS customer_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS customer_share_pct,
    ROUND(AVG(recency_days), 1) AS avg_recency_days,
    ROUND(AVG(frequency), 2) AS avg_orders,
    ROUND(AVG(monetary), 2) AS avg_clv,
    ROUND(SUM(monetary), 2) AS total_segment_revenue,
    ROUND(SUM(monetary) * 100.0 / SUM(SUM(monetary)) OVER (), 2) AS revenue_share_pct
FROM segmented
GROUP BY segment
ORDER BY total_segment_revenue DESC;
