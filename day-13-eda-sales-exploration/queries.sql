-- Day 13 — Exploratory Data Analysis (EDA) on ~5,000 Indian retail orders.
-- Same 6 business questions as python_analysis.py — answers must match.
--
-- Tables: sales (loaded from data/sales.csv by sql_analysis.py).
--
-- Cleaning (identical in both scripts):
--   1. drop rows with a missing amount,
--   2. drop rows with amount <= 0 or quantity <= 0 (wrong entries),
--   3. drop duplicate order_id values (keep the first row loaded).
-- Rows with a missing city or payment method are KEPT.

-- Q1: shape, missing values per column, duplicate order_ids
SELECT COUNT(*) AS total_rows FROM sales;
SELECT
  COUNT(*) - COUNT(amount) AS missing_amount,
  COUNT(*) - COUNT(city) AS missing_city,
  COUNT(*) - COUNT(payment_method) AS missing_payment_method,
  COUNT(*) - COUNT(order_id) AS missing_order_id,
  COUNT(*) - COUNT(quantity) AS missing_quantity,
  COUNT(*) - COUNT(unit_price) AS missing_unit_price
FROM sales;
SELECT COUNT(*) AS duplicate_order_id_rows
FROM (SELECT order_id FROM sales GROUP BY order_id HAVING COUNT(*) > 1);
SELECT COUNT(*) AS rows_amount_le_0 FROM sales WHERE amount <= 0;
SELECT COUNT(*) AS rows_quantity_le_0 FROM sales WHERE quantity <= 0;
SELECT MIN(order_date) AS first_date, MAX(order_date) AS last_date FROM sales;

-- Cleaning views
CREATE VIEW valid AS
SELECT * FROM sales
WHERE amount IS NOT NULL AND amount > 0 AND quantity > 0;

CREATE VIEW cleaned AS
SELECT * FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY rowid) AS rn
  FROM valid
) WHERE rn = 1;

-- Q2: clean totals + median order value
SELECT COUNT(*) AS clean_orders,
       ROUND(SUM(amount), 2) AS total_revenue,
       ROUND(AVG(amount), 2) AS avg_order_value
FROM cleaned;
WITH ranked AS (
  SELECT amount,
         ROW_NUMBER() OVER (ORDER BY amount) AS rn,
         COUNT(*) OVER () AS n
  FROM cleaned
)
SELECT ROUND(AVG(amount), 2) AS median_order_value
FROM ranked
WHERE rn IN ((n + 1) / 2, (n + 2) / 2);

-- Q3: revenue by category (clean)
SELECT category,
       COUNT(*) AS orders,
       ROUND(SUM(amount), 2) AS revenue,
       ROUND(100.0 * SUM(amount) / (SELECT SUM(amount) FROM cleaned), 2) AS pct_of_revenue
FROM cleaned
GROUP BY category
ORDER BY revenue DESC;

-- Q4: revenue by city (clean — rows with no city are excluded from the groups)
SELECT city,
       COUNT(*) AS orders,
       ROUND(SUM(amount), 2) AS revenue,
       ROUND(100.0 * SUM(amount) / (SELECT SUM(amount) FROM cleaned), 2) AS pct_of_revenue
FROM cleaned
WHERE city IS NOT NULL
GROUP BY city
ORDER BY revenue DESC;
SELECT COUNT(*) AS orders_with_no_city FROM cleaned WHERE city IS NULL;

-- Q5: revenue by month (clean)
SELECT strftime('%Y-%m', order_date) AS month,
       COUNT(*) AS orders,
       ROUND(SUM(amount), 2) AS revenue
FROM cleaned
GROUP BY month
ORDER BY month;

-- Q6: outliers (mean + 3 x population std) and correlation
SELECT ROUND(AVG(amount), 2) AS mean_amount,
       ROUND(SQRT(AVG(amount * amount) - AVG(amount) * AVG(amount)), 2) AS std_amount,
       ROUND(AVG(amount) + 3 * SQRT(AVG(amount * amount) - AVG(amount) * AVG(amount)), 2)
         AS outlier_threshold,
       ROUND(MAX(amount), 2) AS largest_order
FROM cleaned;
SELECT COUNT(*) AS outlier_orders,
       ROUND(SUM(amount), 2) AS outlier_revenue,
       ROUND(100.0 * SUM(amount) / (SELECT SUM(amount) FROM cleaned), 2) AS pct_of_revenue
FROM cleaned
WHERE amount > (SELECT AVG(amount) + 3 * SQRT(AVG(amount * amount) - AVG(amount) * AVG(amount))
                 FROM cleaned);
SELECT ROUND(
  (COUNT(*) * SUM(quantity * amount) - SUM(quantity) * SUM(amount))
  / SQRT((COUNT(*) * SUM(quantity * quantity) - SUM(quantity) * SUM(quantity))
       * (COUNT(*) * SUM(amount * amount) - SUM(amount) * SUM(amount))), 4)
  AS corr_quantity_amount
FROM cleaned;
SELECT ROUND(
  (COUNT(*) * SUM(unit_price * quantity) - SUM(unit_price) * SUM(quantity))
  / SQRT((COUNT(*) * SUM(unit_price * unit_price) - SUM(unit_price) * SUM(unit_price))
       * (COUNT(*) * SUM(quantity * quantity) - SUM(quantity) * SUM(quantity))), 4)
  AS corr_unit_price_quantity
FROM cleaned;
