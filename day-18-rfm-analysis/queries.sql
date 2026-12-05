-- Day 18 — RFM Analysis: Recency, Frequency, Monetary (SQL / SQLite).
-- Dataset: data/orders.csv — 1,583 orders of an Indian online store,
-- Jan-Nov 2026, 850 customers, 10 cities. Same 6 business questions
-- as python_analysis.py — answers must match the pandas run.
--
-- Cleaning (identical to the Python script), done once in the
-- `cleaned` view:
--   1. drop rows with a missing order_date,
--   2. drop rows with a missing amount,
--   3. drop rows with amount <= 0 (negative and zero amounts are
--      wrong entries, not real orders),
--   4. drop duplicate order_id values (keep the first row loaded).
-- Reference date ("today") is 2026-11-30, the last day in the data.
-- Scores are quintiles (NTILE 5): the most recent fifth of customers
-- scores R=5, the most frequent fifth scores F=5, the biggest
-- spenders score M=5. Ties break on customer_id, exactly as the
-- pandas sort does, so both scripts agree.
--
-- Segment rules (checked in this order):
--   Best    : R>=4 and F>=4 and M>=4
--   Loyal   : F>=4 and R>=3
--   At risk : R<=2 and F>=3
--   New     : R>=4 and F<=2
--   Lost    : R<=2 and F<=2
--   Others  : everything else

CREATE VIEW cleaned AS
SELECT order_id, customer_id, order_date, amount, city
FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY order_id
                                 ORDER BY rowid) AS rn
    FROM orders
    WHERE order_date IS NOT NULL
      AND amount IS NOT NULL
      AND amount > 0
)
WHERE rn = 1;

-- RFM per customer, then quintile scores, then the segment.
CREATE VIEW segmented AS
WITH rfm_base AS (
    SELECT customer_id,
           CAST(julianday('2026-11-30') - julianday(MAX(order_date))
                AS INTEGER) AS recency_days,
           COUNT(*) AS frequency,
           SUM(CAST(amount AS INTEGER)) AS monetary
    FROM cleaned
    GROUP BY customer_id
),
scored AS (
    SELECT customer_id, recency_days, frequency, monetary,
           6 - NTILE(5) OVER (ORDER BY recency_days ASC,
                               customer_id ASC) AS r_score,
           NTILE(5) OVER (ORDER BY frequency ASC,
                           customer_id ASC) AS f_score,
           NTILE(5) OVER (ORDER BY monetary ASC,
                           customer_id ASC) AS m_score
    FROM rfm_base
)
SELECT customer_id, recency_days, frequency, monetary,
       r_score, f_score, m_score,
       r_score + f_score + m_score AS rfm_score,
       CASE
           WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4
               THEN 'Best'
           WHEN f_score >= 4 AND r_score >= 3 THEN 'Loyal'
           WHEN r_score <= 2 AND f_score >= 3 THEN 'At risk'
           WHEN r_score >= 4 AND f_score <= 2 THEN 'New'
           WHEN r_score <= 2 AND f_score <= 2 THEN 'Lost'
           ELSE 'Others'
       END AS segment
FROM scored;

-- Q1: RFM overview (reference date 2026-11-30)
-- Averages are rounded half-up from exact integers:
-- CAST((value * 100.0 / total + 0.5) AS INTEGER) / 100.0 — the same
-- rule the Python side uses with Decimal, so both agree.
SELECT COUNT(*) AS customers,
       SUM(monetary) AS total_revenue,
       CAST((SUM(recency_days) * 100.0 / COUNT(*) + 0.5)
            AS INTEGER) / 100.0 AS avg_recency_days,
       CAST((SUM(frequency) * 100.0 / COUNT(*) + 0.5)
            AS INTEGER) / 100.0 AS avg_frequency,
       CAST((SUM(monetary) * 100.0 / COUNT(*) + 0.5)
            AS INTEGER) / 100.0 AS avg_monetary
FROM segmented;

-- Q2: Customers scoring 5 on each RFM letter
SELECT SUM(CASE WHEN r_score = 5 THEN 1 ELSE 0 END) AS recency_5,
       CAST((SUM(CASE WHEN r_score = 5 THEN 1 ELSE 0 END)
             * 10000.0 / COUNT(*) + 0.5) AS INTEGER) / 100.0
           AS recency_5_pct,
       SUM(CASE WHEN f_score = 5 THEN 1 ELSE 0 END) AS frequency_5,
       CAST((SUM(CASE WHEN f_score = 5 THEN 1 ELSE 0 END)
             * 10000.0 / COUNT(*) + 0.5) AS INTEGER) / 100.0
           AS frequency_5_pct,
       SUM(CASE WHEN m_score = 5 THEN 1 ELSE 0 END) AS monetary_5,
       CAST((SUM(CASE WHEN m_score = 5 THEN 1 ELSE 0 END)
             * 10000.0 / COUNT(*) + 0.5) AS INTEGER) / 100.0
           AS monetary_5_pct,
       SUM(CASE WHEN r_score = 5 AND f_score = 5 AND m_score = 5
                THEN 1 ELSE 0 END) AS perfect_555
FROM segmented;

-- Q3: Customers and revenue by segment
SELECT segment,
       COUNT(*) AS customers,
       SUM(monetary) AS revenue,
       CAST((SUM(monetary) * 10000.0
             / (SELECT SUM(monetary) FROM segmented) + 0.5)
            AS INTEGER) / 100.0 AS revenue_share_pct,
       CAST((SUM(monetary) * 100.0 / COUNT(*) + 0.5)
            AS INTEGER) / 100.0 AS avg_monetary
FROM segmented
GROUP BY segment
ORDER BY revenue DESC;

-- Q4: Best customers — count, revenue, share of total
SELECT COUNT(*) AS best_customers,
       CAST((COUNT(*) * 10000.0
             / (SELECT COUNT(*) FROM segmented) + 0.5)
            AS INTEGER) / 100.0 AS best_customers_pct,
       SUM(monetary) AS best_revenue,
       CAST((SUM(monetary) * 10000.0
             / (SELECT SUM(monetary) FROM segmented) + 0.5)
            AS INTEGER) / 100.0 AS best_revenue_pct
FROM segmented
WHERE segment = 'Best';

-- Q4b: Top 5 customers by RFM score, then spend
SELECT customer_id, r_score, f_score, m_score, rfm_score,
       monetary, recency_days
FROM segmented
ORDER BY rfm_score DESC, monetary DESC, customer_id ASC
LIMIT 5;

-- Q5: Revenue at risk (At risk + Lost customers)
SELECT COUNT(*) AS atrisk_lost_customers,
       CAST((COUNT(*) * 10000.0
             / (SELECT COUNT(*) FROM segmented) + 0.5)
            AS INTEGER) / 100.0 AS atrisk_lost_customers_pct,
       SUM(monetary) AS atrisk_lost_revenue,
       CAST((SUM(monetary) * 10000.0
             / (SELECT SUM(monetary) FROM segmented) + 0.5)
            AS INTEGER) / 100.0 AS atrisk_lost_revenue_pct,
       SUM(CASE WHEN segment = 'At risk' THEN 1 ELSE 0 END)
           AS atrisk_customers,
       SUM(CASE WHEN segment = 'Lost' THEN 1 ELSE 0 END)
           AS lost_customers
FROM segmented
WHERE segment IN ('At risk', 'Lost');

-- Q6: One-time buyers (exactly 1 order)
SELECT COUNT(*) AS one_time_buyers,
       CAST((COUNT(*) * 10000.0
             / (SELECT COUNT(*) FROM segmented) + 0.5)
            AS INTEGER) / 100.0 AS one_time_buyers_pct,
       SUM(monetary) AS one_time_revenue,
       CAST((SUM(monetary) * 10000.0
             / (SELECT SUM(monetary) FROM segmented) + 0.5)
            AS INTEGER) / 100.0 AS one_time_revenue_pct
FROM segmented
WHERE frequency = 1;
