-- Day 28: same questions as python_analysis.py, in SQL.
-- Cleaning rules are the same: first row per order_id, amount
-- present and above 0, city/status spelling fixed, missing
-- city becomes 'Unknown'. Only Delivered orders are revenue.

CREATE VIEW clean_orders AS
WITH numbered AS (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY rowid) AS rn
    FROM orders_raw
)
SELECT
    order_id,
    order_date,
    customer_id,
    CASE
        WHEN city IS NULL OR TRIM(city) = '' THEN 'Unknown'
        ELSE UPPER(SUBSTR(TRIM(city), 1, 1)) || LOWER(SUBSTR(TRIM(city), 2))
    END AS city,
    category,
    product,
    UPPER(SUBSTR(TRIM(status), 1, 1)) || LOWER(SUBSTR(TRIM(status), 2)) AS status,
    quantity,
    CAST(amount AS INTEGER) AS amount
FROM numbered
WHERE rn = 1 AND amount IS NOT NULL AND amount > 0;

-- Cleaning counts
SELECT
    (SELECT COUNT(*) FROM orders_raw) AS raw_rows,
    (SELECT COUNT(*) FROM orders_raw)
        - (SELECT COUNT(DISTINCT order_id) FROM orders_raw) AS duplicates_removed,
    (SELECT COUNT(DISTINCT order_id) FROM orders_raw)
        - (SELECT COUNT(*) FROM clean_orders) AS bad_amount_removed,
    (SELECT COUNT(*) FROM clean_orders WHERE city = 'Unknown') AS missing_city,
    (SELECT COUNT(*) FROM clean_orders) AS clean_orders;

-- Q1: delivered orders, total revenue, average order value
SELECT COUNT(*) AS delivered_orders,
       SUM(amount) AS total_revenue,
       ROUND(SUM(amount) * 1.0 / COUNT(*), 2) AS aov
FROM clean_orders
WHERE status = 'Delivered';

-- Q2: top 3 cities by revenue, with share of total
SELECT city,
       SUM(amount) AS revenue,
       ROUND(SUM(amount) * 100.0 /
             (SELECT SUM(amount) FROM clean_orders WHERE status = 'Delivered'), 2) AS share
FROM clean_orders
WHERE status = 'Delivered'
GROUP BY city
ORDER BY revenue DESC
LIMIT 3;

-- Q3: revenue by category, with share of total
SELECT category,
       SUM(amount) AS revenue,
       ROUND(SUM(amount) * 100.0 /
             (SELECT SUM(amount) FROM clean_orders WHERE status = 'Delivered'), 2) AS share
FROM clean_orders
WHERE status = 'Delivered'
GROUP BY category
ORDER BY revenue DESC;

-- Q4: returns and cancelled orders
SELECT
    (SELECT COUNT(*) FROM clean_orders WHERE status = 'Returned') AS returned_orders,
    ROUND((SELECT COUNT(*) FROM clean_orders WHERE status = 'Returned') * 100.0 /
          (SELECT COUNT(*) FROM clean_orders
           WHERE status IN ('Delivered', 'Returned')), 2) AS return_rate,
    (SELECT SUM(amount) FROM clean_orders WHERE status = 'Returned') AS returned_amount,
    (SELECT COUNT(*) FROM clean_orders WHERE status = 'Cancelled') AS cancelled_orders;

-- Q5: best product by revenue
SELECT product, SUM(amount) AS revenue, SUM(quantity) AS units
FROM clean_orders
WHERE status = 'Delivered'
GROUP BY product
ORDER BY revenue DESC
LIMIT 1;

-- Q6: best day, and October vs November revenue
WITH daily AS (
    SELECT order_date, SUM(amount) AS revenue
    FROM clean_orders
    WHERE status = 'Delivered'
    GROUP BY order_date
),
monthly AS (
    SELECT SUBSTR(order_date, 1, 7) AS month, SUM(amount) AS revenue
    FROM clean_orders
    WHERE status = 'Delivered'
    GROUP BY month
)
SELECT
    (SELECT order_date FROM daily ORDER BY revenue DESC LIMIT 1) AS best_day,
    (SELECT MAX(revenue) FROM daily) AS best_day_revenue,
    (SELECT revenue FROM monthly WHERE month = '2026-10') AS oct_revenue,
    (SELECT revenue FROM monthly WHERE month = '2026-11') AS nov_revenue,
    ROUND(((SELECT revenue FROM monthly WHERE month = '2026-11')
         - (SELECT revenue FROM monthly WHERE month = '2026-10')) * 100.0 /
          (SELECT revenue FROM monthly WHERE month = '2026-10'), 2) AS change_percent;
