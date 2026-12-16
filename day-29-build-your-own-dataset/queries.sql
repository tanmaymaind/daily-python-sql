-- Day 29: same questions as python_analysis.py, in SQL.
-- Cleaning rules are the same: first row per order_id, amount
-- present and above 0, city spelling fixed, missing city and
-- channel become 'Unknown'. Only Delivered orders are revenue.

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
    plan_type,
    meal_type,
    COALESCE(NULLIF(TRIM(channel), ''), 'Unknown') AS channel,
    payment_method,
    status,
    quantity,
    CAST(amount AS INTEGER) AS amount
FROM numbered
WHERE rn = 1 AND amount IS NOT NULL AND amount > 0;

-- Raw and clean row counts
SELECT (SELECT COUNT(*) FROM orders_raw) AS raw_rows,
       (SELECT COUNT(*) FROM clean_orders) AS clean_rows;

-- Q1: delivered orders, total revenue, average order value
SELECT COUNT(*) AS delivered_orders,
       SUM(amount) AS total_revenue,
       ROUND(SUM(amount) * 1.0 / COUNT(*), 2) AS avg_order
FROM clean_orders
WHERE status = 'Delivered';

-- Q2: revenue by city, with share of total
SELECT city,
       SUM(amount) AS revenue,
       ROUND(SUM(amount) * 100.0 /
             (SELECT SUM(amount) FROM clean_orders
              WHERE status = 'Delivered'), 2) AS share
FROM clean_orders
WHERE status = 'Delivered'
GROUP BY city
ORDER BY revenue DESC;

-- Q3: orders and revenue by meal type
SELECT meal_type,
       COUNT(*) AS orders,
       ROUND(COUNT(*) * 100.0 /
             (SELECT COUNT(*) FROM clean_orders
              WHERE status = 'Delivered'), 2) AS share,
       SUM(amount) AS revenue
FROM clean_orders
WHERE status = 'Delivered'
GROUP BY meal_type
ORDER BY revenue DESC;

-- Q4: weekday vs weekend
-- strftime('%w', ...) gives 0 for Sunday and 6 for Saturday
SELECT CASE WHEN strftime('%w', order_date) IN ('0', '6')
            THEN 'Weekend' ELSE 'Weekday' END AS day_type,
       COUNT(*) AS orders,
       ROUND(COUNT(*) * 100.0 /
             (SELECT COUNT(*) FROM clean_orders
              WHERE status = 'Delivered'), 2) AS share,
       SUM(amount) AS revenue
FROM clean_orders
WHERE status = 'Delivered'
GROUP BY day_type
ORDER BY orders DESC;

-- Q5: cancellation rate by channel
SELECT channel,
       COUNT(*) AS orders,
       SUM(CASE WHEN status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled,
       ROUND(SUM(CASE WHEN status = 'Cancelled' THEN 1 ELSE 0 END) * 100.0
             / COUNT(*), 2) AS cancel_rate
FROM clean_orders
GROUP BY channel
ORDER BY channel;

-- Q6: monthly orders, revenue and growth
WITH monthly AS (
    SELECT SUBSTR(order_date, 1, 7) AS month,
           COUNT(*) AS orders,
           SUM(amount) AS revenue
    FROM clean_orders
    WHERE status = 'Delivered'
    GROUP BY month
)
SELECT month,
       orders,
       revenue,
       ROUND((revenue - LAG(revenue) OVER (ORDER BY month)) * 100.0
             / LAG(revenue) OVER (ORDER BY month), 2) AS growth
FROM monthly
ORDER BY month;

-- Design check: lunch share and UPI share of clean orders
SELECT ROUND(SUM(CASE WHEN plan_type = 'Lunch' THEN 1 ELSE 0 END) * 100.0
             / COUNT(*), 2) AS lunch_share,
       ROUND(SUM(CASE WHEN payment_method = 'UPI' THEN 1 ELSE 0 END) * 100.0
             / COUNT(*), 2) AS upi_share
FROM clean_orders;
