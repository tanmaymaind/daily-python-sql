-- Day 24 - Churn: no order in 90 days = churn risk (SQL / SQLite)
-- Business question: as of 30 Nov 2026, how many customers have not
-- ordered in more than 90 days, how much past revenue do they
-- represent, and where (city, channel) is the risk worst?
-- Tables loaded by sql_analysis.py: customers_raw, orders_raw
-- (every column TEXT, exactly as in the CSVs).
-- A clean order is the first row per order_id, with a known
-- customer, amount > 0 and date on or before 2026-11-30.
-- Status from the LAST clean order: Active 0-90 days ago,
-- At risk 91-180, Churned more than 180, Never ordered.
-- Money is counted in paise (integers), percentages are rounded
-- half-up to 2 decimals - both match python_analysis.py exactly.

-- Setup 1: one row per customer (drop the 10 duplicate rows)
CREATE VIEW customers_clean AS
SELECT customer_id, name, city, acquisition_channel, signup_date
FROM (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY customer_id
                              ORDER BY rowid) AS rn
    FROM customers_raw
)
WHERE rn = 1;

-- Setup 2: clean orders only (first row per order_id, known
-- customer, amount > 0, not dated after 30 Nov 2026)
CREATE VIEW orders_clean AS
SELECT order_id, customer_id, order_date,
       CAST(ROUND(CAST(order_amount AS REAL) * 100) AS INTEGER)
           AS amount_paise
FROM (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY order_id
                              ORDER BY rowid) AS rn
    FROM orders_raw
) o
WHERE rn = 1
  AND customer_id IN (SELECT customer_id FROM customers_clean)
  AND CAST(order_amount AS REAL) > 0
  AND order_date <= '2026-11-30';

-- Setup 3: one row per customer with status (LEFT JOIN keeps the
-- customers who never ordered - they are part of the answer)
CREATE VIEW customer_summary AS
SELECT c.customer_id, c.name, c.city, c.acquisition_channel,
       COUNT(o.order_id) AS orders,
       COALESCE(SUM(o.amount_paise), 0) AS spend_paise,
       MAX(o.order_date) AS last_order,
       CASE WHEN MAX(o.order_date) IS NULL THEN NULL
            ELSE CAST(julianday('2026-11-30')
                      - julianday(MAX(o.order_date)) AS INTEGER)
       END AS days_since,
       CASE
           WHEN COUNT(o.order_id) = 0 THEN 'Never ordered'
           WHEN julianday('2026-11-30')
                - julianday(MAX(o.order_date)) <= 90 THEN 'Active'
           WHEN julianday('2026-11-30')
                - julianday(MAX(o.order_date)) <= 180 THEN 'At risk'
           ELSE 'Churned'
       END AS status
FROM customers_clean c
LEFT JOIN orders_clean o ON o.customer_id = c.customer_id
GROUP BY c.customer_id, c.name, c.city, c.acquisition_channel;

-- Q1: overview (median = middle value of days_since, averaged
-- over the two middle rows when the count is even)
SELECT
    (SELECT COUNT(*) FROM customers_raw) AS customer_rows,
    (SELECT COUNT(*) FROM customers_clean) AS unique_customers,
    (SELECT COUNT(*) FROM orders_raw) AS order_rows,
    (SELECT COUNT(*) FROM orders_clean) AS clean_orders,
    (SELECT COUNT(*) FROM customer_summary WHERE orders > 0)
        AS ordering_customers,
    (SELECT COUNT(*) FROM customer_summary WHERE orders = 0)
        AS never_ordered,
    (SELECT SUM(spend_paise) FROM customer_summary) AS total_paise,
    (SELECT CAST(AVG(days_since) AS INTEGER)
     FROM (SELECT days_since,
                  ROW_NUMBER() OVER (ORDER BY days_since) AS rn,
                  COUNT(*) OVER () AS n
           FROM customer_summary WHERE orders > 0)
     WHERE rn IN ((n + 1) / 2, (n + 2) / 2)) AS median_days;

-- Q2: status breakdown, in a fixed order
SELECT status,
       COUNT(*) AS customers,
       printf('%.2f', CAST(10000.0 * COUNT(*)
              / (SELECT COUNT(*) FROM customer_summary) + 0.5
              AS INTEGER) / 100.0) AS customer_pct,
       SUM(spend_paise) AS spend_paise,
       printf('%.2f', CAST(10000.0 * SUM(spend_paise)
              / (SELECT SUM(spend_paise) FROM customer_summary)
              + 0.5 AS INTEGER) / 100.0) AS revenue_pct
FROM customer_summary
GROUP BY status
ORDER BY CASE status
             WHEN 'Active' THEN 1
             WHEN 'At risk' THEN 2
             WHEN 'Churned' THEN 3
             ELSE 4
         END;

-- Q3: revenue at risk (at risk + churned together)
SELECT
    COUNT(*) AS risk_customers,
    printf('%.2f', CAST(10000.0 * COUNT(*)
           / (SELECT COUNT(*) FROM customer_summary WHERE orders > 0)
           + 0.5 AS INTEGER) / 100.0) AS risk_pct,
    SUM(spend_paise) AS risk_paise,
    printf('%.2f', CAST(10000.0 * SUM(spend_paise)
           / (SELECT SUM(spend_paise) FROM customer_summary)
           + 0.5 AS INTEGER) / 100.0) AS risk_revenue_pct,
    CAST(SUM(spend_paise) * 1.0 / COUNT(*) + 0.5 AS INTEGER)
        AS avg_risk_paise,
    (SELECT CAST(SUM(spend_paise) * 1.0 / COUNT(*) + 0.5 AS INTEGER)
     FROM customer_summary WHERE status = 'Active')
        AS avg_active_paise,
    SUM(CASE WHEN orders = 1 THEN 1 ELSE 0 END) AS one_time_risk,
    printf('%.2f', CAST(10000.0
           * SUM(CASE WHEN orders = 1 THEN 1 ELSE 0 END)
           / COUNT(*) + 0.5 AS INTEGER) / 100.0) AS one_time_pct
FROM customer_summary
WHERE status IN ('At risk', 'Churned');

-- Q4: risk by city (only customers who ever ordered)
SELECT city,
       COUNT(*) AS ordering_customers,
       SUM(CASE WHEN status IN ('At risk', 'Churned')
                THEN 1 ELSE 0 END) AS risk_customers,
       printf('%.2f', CAST(10000.0
              * SUM(CASE WHEN status IN ('At risk', 'Churned')
                         THEN 1 ELSE 0 END)
              / COUNT(*) + 0.5 AS INTEGER) / 100.0) AS risk_pct,
       SUM(CASE WHEN status IN ('At risk', 'Churned')
                THEN spend_paise ELSE 0 END) AS risk_paise
FROM customer_summary
WHERE orders > 0
GROUP BY city
ORDER BY CAST(risk_pct AS REAL) DESC, city ASC;

-- Q5: risk by acquisition channel (only customers who ever ordered)
SELECT acquisition_channel,
       COUNT(*) AS ordering_customers,
       SUM(CASE WHEN status IN ('At risk', 'Churned')
                THEN 1 ELSE 0 END) AS risk_customers,
       printf('%.2f', CAST(10000.0
              * SUM(CASE WHEN status IN ('At risk', 'Churned')
                         THEN 1 ELSE 0 END)
              / COUNT(*) + 0.5 AS INTEGER) / 100.0) AS risk_pct,
       SUM(CASE WHEN status IN ('At risk', 'Churned')
                THEN spend_paise ELSE 0 END) AS risk_paise
FROM customer_summary
WHERE orders > 0
GROUP BY acquisition_channel
ORDER BY CAST(risk_pct AS REAL) DESC, acquisition_channel ASC;

-- Q6: top 5 win-back targets by past spend
SELECT name, customer_id, city, LOWER(status) AS status,
       days_since, orders, spend_paise
FROM customer_summary
WHERE status IN ('At risk', 'Churned')
ORDER BY spend_paise DESC, name ASC
LIMIT 5;
