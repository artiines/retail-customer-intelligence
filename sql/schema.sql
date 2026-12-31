-- PostgreSQL Star Schema for Retail & Customer Intelligence
-- Load CSVs from outputs/powerbi/ using \copy or pgAdmin Import.

CREATE TABLE IF NOT EXISTS dim_customers (
    customer_id          BIGINT PRIMARY KEY,
    primary_country      TEXT NOT NULL,
    first_purchase_date  DATE NOT NULL,
    last_purchase_date   DATE NOT NULL,
    total_orders         INTEGER NOT NULL,
    lifetime_revenue     NUMERIC(12, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_products (
    stock_code           TEXT PRIMARY KEY,
    product_name         TEXT NOT NULL,
    median_unit_price    NUMERIC(10, 2) NOT NULL,
    total_units_sold     BIGINT NOT NULL,
    total_revenue        NUMERIC(14, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_date (
    date                 DATE PRIMARY KEY,
    year                 INTEGER NOT NULL,
    quarter              INTEGER NOT NULL,
    month                INTEGER NOT NULL,
    year_month           TEXT NOT NULL,
    month_label          TEXT NOT NULL,
    day_of_week          INTEGER NOT NULL,
    is_weekend           BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_transactions (
    invoice_no           TEXT NOT NULL,
    stock_code           TEXT NOT NULL REFERENCES dim_products(stock_code),
    customer_id          BIGINT NOT NULL REFERENCES dim_customers(customer_id),
    invoice_date         DATE NOT NULL REFERENCES dim_date(date),
    invoice_ts           TIMESTAMP NOT NULL,
    year_month           TEXT NOT NULL,
    quantity             INTEGER NOT NULL,
    unit_price           NUMERIC(10, 2) NOT NULL,
    line_revenue         NUMERIC(12, 2) NOT NULL,
    country              TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_fact_date ON fact_transactions(invoice_date);
CREATE INDEX IF NOT EXISTS idx_fact_customer ON fact_transactions(customer_id);
CREATE INDEX IF NOT EXISTS idx_fact_product ON fact_transactions(stock_code);
