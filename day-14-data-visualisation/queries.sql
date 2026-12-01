-- Day 14 — Data Visualisation on ~2,400 Indian online-retail orders.
-- Same 5 business questions as python_analysis.py — answers must match.
--
-- Tables: orders (loaded from data/orders.csv by sql_analysis.py).
--
-- Cleaning (identical in both scripts):
--   1. drop rows with a missing amount,
--   2. drop rows with amount <= 0 or quantity <= 0 (wrong entries),
--   3. drop duplicate order_id values (keep the first row loaded).
-- Rows with a missing city or payment method are KEPT.

-- Q1: shape, missing values per column, duplicate order_ids
SELECT COUNT(*) AS total_rows FROM orders;
SELECT
  COUNT(*) - COUNT(amount) AS missing_amount,
  COUNT(*) - COUNT(city) AS missing_city,
  COUNT(*) - COUNT(payment_method) AS missing_payment_method,
  COUNT(*) - COUNT(order_id) AS missing_order_id,
  COUNT(*) - COUNT(quantity) AS missing_quantity,
  COUNT(*) - COUNT(unit_price) AS missing_unit_price
FROM orders;
SELECT COUNT(*) AS duplicate_order_id_rows
FROM (SELECT order_id FROM orders GROUP BY order_id HAVING COUNT(*) > 1);
SELECT COUNT(*) AS rows_amount_le_0 FROM orders WHERE amount <= 0;
SELECT COUNT(*) AS rows_quantity_le_0 FROM orders WHERE quantity <= 0;
SELECT MIN(order_date) AS first_date, MAX(order_date) AS last_date FROM orders;

-- Cleaning views
CREATE VIEW valid AS
SELECT * FROM orders
WHERE amount IS NOT NULL AND amount > 0 AND quantity > 0;

CREATE VIEW cleaned AS
SELECT * FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY rowid) AS rn
  FROM valid
) WHERE rn = 1;

-- Clean totals
SELECT COUNT(*) AS clean_orders,
       ROUND(SUM(amount), 2) AS total_revenue
FROM cleaned;

-- Q1: revenue by category (bar chart)
SELECT category,
       COUNT(*) AS orders,
       ROUND(SUM(amount), 2) AS revenue,
       ROUND(100.0 * SUM(amount) / (SELECT SUM(amount) FROM cleaned), 2) AS pct_of_revenue
FROM cleaned
GROUP BY category
ORDER BY revenue DESC;

-- Q2: revenue by month (line chart)
SELECT strftime('%Y-%m', order_date) AS month,
       COUNT(*) AS orders,
       ROUND(SUM(amount), 2) AS revenue
FROM cleaned
GROUP BY month
ORDER BY month;

-- Q2 follow-up: best month, worst month, Jan to Nov change
WITH monthly AS (
  SELECT strftime('%Y-%m', order_date) AS month,
         ROUND(SUM(amount), 2) AS revenue
  FROM cleaned
  GROUP BY month
)
SELECT
  (SELECT month FROM monthly ORDER BY revenue DESC LIMIT 1) AS best_month,
  (SELECT revenue FROM monthly ORDER BY revenue DESC LIMIT 1) AS best_revenue,
  (SELECT month FROM monthly ORDER BY revenue ASC LIMIT 1) AS worst_month,
  (SELECT revenue FROM monthly ORDER BY revenue ASC LIMIT 1) AS worst_revenue,
  (SELECT revenue FROM monthly WHERE month = '2026-01') AS jan_revenue,
  (SELECT revenue FROM monthly WHERE month = '2026-11') AS nov_revenue,
  ROUND(100.0 * ((SELECT revenue FROM monthly WHERE month = '2026-11')
               - (SELECT revenue FROM monthly WHERE month = '2026-01'))
               / (SELECT revenue FROM monthly WHERE month = '2026-01'), 2)
    AS jan_to_nov_pct_change
FROM monthly LIMIT 1;

-- Q3: quantity vs amount (scatter plot) — correlation and averages
SELECT ROUND(
  (COUNT(*) * SUM(quantity * amount) - SUM(quantity) * SUM(amount))
  / SQRT((COUNT(*) * SUM(quantity * quantity) - SUM(quantity) * SUM(quantity))
       * (COUNT(*) * SUM(amount * amount) - SUM(amount) * SUM(amount))), 4)
  AS corr_quantity_amount,
  ROUND(AVG(quantity), 2) AS avg_quantity,
  ROUND(AVG(amount), 2) AS avg_amount
FROM cleaned;
SELECT category,
       ROUND(AVG(quantity), 2) AS avg_quantity,
       ROUND(AVG(amount), 2) AS avg_amount
FROM cleaned
WHERE category IN ('Grocery', 'Electronics')
GROUP BY category
ORDER BY category;

-- Q4: order-amount distribution (histogram) — mean, median, min, max
SELECT ROUND(AVG(amount), 2) AS mean_amount,
       ROUND(MAX(amount), 2) AS largest_order,
       ROUND(MIN(amount), 2) AS smallest_order
FROM cleaned;
-- Median in integer paise, not from a float average: the two middle
-- amounts are 2540.17 and 2541.16, whose exact average is 2540.665.
-- A float average of those two is 2540.664999... in binary, so
-- ROUND() on it gives 2540.66 while pandas (Decimal half-up) gives
-- 2540.67. Averaging whole paise and rounding that keeps both on
-- 2540.67.
WITH ranked AS (
  SELECT CAST(ROUND(amount * 100) AS INTEGER) AS paise,
         ROW_NUMBER() OVER (ORDER BY amount) AS rn,
         COUNT(*) OVER () AS n
  FROM cleaned
)
SELECT ROUND(AVG(paise), 0) / 100.0 AS median_order_value
FROM ranked
WHERE rn IN ((n + 1) / 2, (n + 2) / 2);
SELECT
  SUM(CASE WHEN amount < 1000 THEN 1 ELSE 0 END) AS under_1000,
  SUM(CASE WHEN amount >= 1000 AND amount < 5000 THEN 1 ELSE 0 END) AS between_1000_5000,
  SUM(CASE WHEN amount >= 5000 AND amount < 20000 THEN 1 ELSE 0 END) AS between_5000_20000,
  SUM(CASE WHEN amount >= 20000 THEN 1 ELSE 0 END) AS above_20000
FROM cleaned;

-- Q5: revenue by payment method (table - rows with no payment method
-- are excluded from the groups, counted separately below)
SELECT payment_method,
       COUNT(*) AS orders,
       ROUND(SUM(amount), 2) AS revenue,
       ROUND(100.0 * SUM(amount) / (SELECT SUM(amount) FROM cleaned), 2) AS pct_of_revenue
FROM cleaned
WHERE payment_method IS NOT NULL
GROUP BY payment_method
ORDER BY revenue DESC;
SELECT COUNT(*) AS orders_with_no_payment_method,
       ROUND(SUM(amount), 2) AS revenue_no_payment_method
FROM cleaned
WHERE payment_method IS NULL;
