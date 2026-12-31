# Retail & Customer Intelligence Report

## 1. Executive Summary
* **Total Net Revenue Analyzed:** $8,886,657.04 across **18,532** orders and **4,338** unique customers
* **Average Order Value (AOV):** $479.53
* **Repeat Purchase Rate:** **65.6%** of customers ordered 2+ times, generating **93.1%** of total revenue
* **Geographic Concentration:** United Kingdom accounts for **82.0%** of total revenue

---

## 2. Data Cleaning Audit (Polars ETL)
| Pipeline Stage | Row Count |
|---|---:|
| Raw UCI Transactions | 541,909 |
| Cancelled Invoices (`C...`) Removed | -9,288 |
| Missing `CustomerID` Removed | -134,697 |
| Invalid Quantity / Price Removed | -2,517 |
| Exact Duplicates Removed | -5,194 |
| **Final Clean Sales Rows** | **392,690** |

---

## 3. Statistical Findings
1. **Repeat Buyers Spend More per Order (Mann-Whitney U Test):**
   * Repeat buyer median order value: **$303.65** vs. one-time buyer median: **$255.91**
   * `U = 13,670,828`, `p = 1.60e-06` (statistically significant difference at alpha = 0.01)
2. **Strong Q4 Seasonality:**
   * Peak month was **2011-11** with **$1,155,668.61** in revenue.
   * Oct–Nov average monthly revenue ($1,095,656) is **+75.8%** higher than the Jan–Sep baseline ($623,081).
3. **Pareto Product Concentration:**
   * **776 SKUs** (**21.2%** of the 3,665 catalog items) generate **80%** of total revenue.
4. **RFM Customer Segmentation:**
   * **Champions:** **980** customers (22.59%) driving **65.25%** of revenue ($5,798,569)
   * **At Risk:** **602** customers ($820,687 historical revenue)

---

## 4. Business Recommendations (Quantified)
1. **Launch a Second-Order Activation Campaign Within 30 Days:**
   * *Why:* Repeat buyers generate **93.1%** of revenue and have a higher median order value ($303.65 vs. $255.91). Converting just **10%** of one-time buyers into repeat buyers adds meaningful recurring margin without new acquisition spend.
2. **Protect Top 776 Core SKUs Ahead of Q4 Peak:**
   * *Why:* Just **21.2%** of products drive **80%** of revenue, and Oct–Nov demand surges **+75.8%**. Locking in safety stock for these top SKUs by September prevents peak-season stockouts.
3. **Run a Win-Back Sequence for At-Risk High-Value Buyers:**
   * *Why:* **602** customers ($820,687 historical revenue) have lapsed. Offering a targeted tiered bundle or wholesale restock reminder recovers high-CLV accounts at lower cost than paid acquisition.
