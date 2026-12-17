-- Day 30 - Summary Project (SQL side)
-- Same cleaning and same 6 questions as python_analysis.py.
-- First a cleaned view, then every query reads from that view.

-- Cleaning: keep first row per order_id, drop rows where amount
-- does not match quantity * price - discount, fix city spelling
-- (" mumbai " / "MUMBAI" -> "Mumbai"), missing city/channel
-- becomes "Unknown".
CREATE VIEW clean_orders AS
SELECT
    order_id,
    order_date,
    customer_id,
    CASE
        WHEN city IS NULL OR TRIM(city) = '' THEN 'Unknown'
        ELSE UPPER(SUBSTR(TRIM(city), 1, 1))
             || LOWER(SUBSTR(TRIM(city), 2))
    END AS city,
    category,
    product,
    CASE
        WHEN channel IS NULL OR TRIM(channel) = '' THEN 'Unknown'
        ELSE channel
    END AS channel,
    payment_method,
    status,
    quantity,
    price,
    discount,
    amount
FROM (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY rowid) AS rn
    FROM store_orders
)
WHERE rn = 1
  AND amount = quantity * price - discount;

-- Q1. Total delivered orders, revenue and average order value?
SELECT COUNT(*) AS delivered_orders,
       SUM(amount) AS total_revenue,
       ROUND(AVG(amount), 2) AS avg_order_value
FROM clean_orders
WHERE status = 'Delivered';

-- Q2. Which category brings the most revenue?
SELECT category,
       SUM(amount) AS revenue,
       ROUND(SUM(amount) * 100.0 /
             (SELECT SUM(amount) FROM clean_orders
              WHERE status = 'Delivered'), 2) AS share_pct
FROM clean_orders
WHERE status = 'Delivered'
GROUP BY category
ORDER BY revenue DESC;

-- Q3. How did revenue move month by month?
SELECT SUBSTR(order_date, 1, 7) AS month,
       SUM(amount) AS revenue
FROM clean_orders
WHERE status = 'Delivered'
GROUP BY month
ORDER BY month;

-- Q4. Which city brings the most revenue?
SELECT city,
       SUM(amount) AS revenue,
       ROUND(SUM(amount) * 100.0 /
             (SELECT SUM(amount) FROM clean_orders
              WHERE status = 'Delivered'), 2) AS share_pct
FROM clean_orders
WHERE status = 'Delivered'
GROUP BY city
ORDER BY revenue DESC;

-- Q5. Which category gets returned the most?
SELECT category,
       SUM(CASE WHEN status = 'Returned' THEN 1 ELSE 0 END) AS returned,
       COUNT(*) AS total_orders,
       ROUND(SUM(CASE WHEN status = 'Returned' THEN 1 ELSE 0 END)
             * 100.0 / COUNT(*), 2) AS return_rate_pct
FROM clean_orders
GROUP BY category
ORDER BY category;

-- Q6a. Top 5 products by revenue
SELECT product, SUM(amount) AS revenue
FROM clean_orders
WHERE status = 'Delivered'
GROUP BY product
ORDER BY revenue DESC
LIMIT 5;

-- Q6b. How many customers ordered more than once?
SELECT
    SUM(CASE WHEN orders > 1 THEN 1 ELSE 0 END) AS repeat_customers,
    COUNT(*) AS total_customers
FROM (
    SELECT customer_id, COUNT(*) AS orders
    FROM clean_orders
    WHERE status = 'Delivered'
    GROUP BY customer_id
);
