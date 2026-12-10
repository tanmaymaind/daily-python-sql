-- Day 23 — 4-table JOIN: orders + customers + products + payments
-- (SQL / SQLite).
-- Dataset: data/ (synthetic practice data, seed 23) — 400 customers,
-- 60 products, 1500 orders, 1505 payments. Same 6 business questions
-- as python_analysis.py — answers must match the pandas run.
--
-- The whole exercise is one view, `joined`: one row per order, with
-- the customer, the product and the order's payments joined in.
--   * LEFT JOIN everywhere, because the dirty rows must stay visible:
--     12 orders have no customer, 8 point at product P999 which does
--     not exist, 20 orders have no payment at all, and 15 payments
--     point at orders O9001-O9015 which do not exist.
--   * A payment row with amount 0 is a failed payment: it counts as
--     a payment row, but as Rs. 0 collected.
--   * Money is counted in paise (integers) in both scripts, so a
--     rupee never splits into fractions: billed = quantity * price,
--     paid = the sum of the order's payments.
--   * Split payments always share one method, so MIN(payment_method)
--     gives each order exactly one method and the billed value is
--     never counted twice.
--   * Timing uses julianday(payment_date) - julianday(order_date):
--     both dates are midnights, so the difference is an exact integer
--     number of days.

CREATE VIEW joined AS
WITH pay_agg AS (
    SELECT order_id,
        SUM(CAST(ROUND(paid_amount * 100) AS INTEGER)) AS paid_paise,
        COUNT(*) AS n_payments,
        MIN(payment_method) AS payment_method
    FROM payments_raw
    GROUP BY order_id
)
SELECT o.order_id,
    NULLIF(o.customer_id, '') AS customer_id,
    o.product_id,
    o.order_date,
    CAST(o.quantity AS INTEGER) AS quantity,
    c.name AS customer_name,
    c.city,
    p.product_name,
    p.category,
    p.price,
    CASE WHEN p.product_id IS NULL THEN NULL
         ELSE CAST(ROUND(CAST(o.quantity AS INTEGER) * p.price * 100)
                   AS INTEGER)
    END AS billed_paise,
    COALESCE(pa.paid_paise, 0) AS paid_paise,
    CASE WHEN pa.order_id IS NULL THEN 0 ELSE 1 END AS has_payment,
    pa.payment_method
FROM orders_raw o
LEFT JOIN customers_raw c
    ON c.customer_id = NULLIF(o.customer_id, '')
LEFT JOIN products_raw p
    ON p.product_id = o.product_id
LEFT JOIN pay_agg pa
    ON pa.order_id = o.order_id;

CREATE VIEW pay_timing AS
SELECT p.payment_id,
    p.order_id,
    p.payment_method,
    CAST(julianday(p.payment_date) - julianday(o.order_date)
         AS INTEGER) AS days_to_pay
FROM payments_raw p
JOIN orders_raw o
    ON o.order_id = p.order_id;

-- Q1: overview — table sizes, join coverage, orphan and dirty rows
SELECT
    (SELECT COUNT(*) FROM customers_raw) AS n_customers,
    (SELECT COUNT(*) FROM products_raw) AS n_products,
    (SELECT COUNT(*) FROM orders_raw) AS n_orders,
    (SELECT COUNT(*) FROM payments_raw) AS n_payments,
    SUM(CASE WHEN customer_id IS NOT NULL THEN 1 ELSE 0 END)
        AS with_customer,
    SUM(CASE WHEN billed_paise IS NOT NULL THEN 1 ELSE 0 END)
        AS with_product,
    SUM(has_payment) AS with_payment,
    SUM(CASE WHEN has_payment = 0 THEN 1 ELSE 0 END) AS no_payment,
    (SELECT COUNT(*) FROM payments_raw p
     WHERE NOT EXISTS (SELECT 1 FROM orders_raw o
                       WHERE o.order_id = p.order_id))
        AS orphan_payments,
    SUM(CASE WHEN customer_id IS NULL THEN 1 ELSE 0 END)
        AS no_customer,
    SUM(CASE WHEN category IS NULL THEN 1 ELSE 0 END)
        AS unknown_product
FROM joined;

-- Q2: billed vs collected, by payment method
SELECT m.payment_method,
    (SELECT COUNT(*) FROM payments_raw p
     WHERE p.payment_method = m.payment_method) AS n_payments,
    (SELECT COALESCE(SUM(billed_paise), 0) FROM joined j
     WHERE j.payment_method = m.payment_method) AS billed_paise,
    (SELECT COALESCE(
         SUM(CAST(ROUND(paid_amount * 100) AS INTEGER)), 0)
     FROM payments_raw p
     WHERE p.payment_method = m.payment_method) AS paid_paise
FROM (SELECT DISTINCT payment_method FROM payments_raw) m;

-- Q3b: top 5 categories by paid revenue
SELECT category, SUM(paid_paise) AS paid_paise
FROM joined
WHERE category IS NOT NULL
GROUP BY category
ORDER BY paid_paise DESC, category ASC
LIMIT 5;

-- Q3c: top 5 cities by paid revenue
SELECT city, SUM(paid_paise) AS paid_paise
FROM joined
WHERE city IS NOT NULL
GROUP BY city
ORDER BY paid_paise DESC, city ASC
LIMIT 5;

-- Q4: money stuck — unpaid, partial, overpaid, zero-paid orders
-- (only orders with a known product have a billable value)
SELECT
    SUM(CASE WHEN has_payment = 0 THEN 1 ELSE 0 END)
        AS nopay_count,
    SUM(CASE WHEN has_payment = 0 THEN billed_paise ELSE 0 END)
        AS nopay_value_paise,
    SUM(CASE WHEN has_payment = 1 AND paid_paise > 0
                  AND paid_paise < billed_paise THEN 1 ELSE 0 END)
        AS partial_count,
    SUM(CASE WHEN has_payment = 1 AND paid_paise > 0
                  AND paid_paise < billed_paise
             THEN billed_paise - paid_paise ELSE 0 END)
        AS partial_shortfall_paise,
    SUM(CASE WHEN paid_paise > billed_paise THEN 1 ELSE 0 END)
        AS over_count,
    SUM(CASE WHEN paid_paise > billed_paise
             THEN paid_paise - billed_paise ELSE 0 END)
        AS over_excess_paise,
    SUM(CASE WHEN has_payment = 1 AND paid_paise = 0 THEN 1 ELSE 0 END)
        AS zero_count
FROM joined
WHERE billed_paise IS NOT NULL;

-- Q5b: top 5 customers by paid revenue
SELECT customer_id, customer_name, city, SUM(paid_paise) AS paid_paise
FROM joined
WHERE customer_id IS NOT NULL
GROUP BY customer_id, customer_name, city
ORDER BY paid_paise DESC, customer_id ASC
LIMIT 5;

-- Q5c: customers who never ordered; customers who ordered but paid
-- nothing at all
SELECT
    (SELECT COUNT(*) FROM customers_raw c
     WHERE NOT EXISTS (SELECT 1 FROM orders_raw o
                       WHERE o.customer_id = c.customer_id))
        AS never_ordered,
    (SELECT COUNT(*) FROM (
        SELECT c.customer_id
        FROM customers_raw c
        LEFT JOIN joined j ON j.customer_id = c.customer_id
        GROUP BY c.customer_id
        HAVING COUNT(j.order_id) > 0
           AND COALESCE(SUM(j.paid_paise), 0) = 0))
        AS ordered_no_pay;

-- Q6b: average days from order to payment, by method
SELECT payment_method, ROUND(AVG(days_to_pay), 2) AS avg_days
FROM pay_timing
GROUP BY payment_method;

-- Q6c: payment speed — same day, within 7 days, after 7 days
SELECT COUNT(*) AS n_matched,
    ROUND(100.0 * SUM(CASE WHEN days_to_pay = 0 THEN 1 ELSE 0 END)
          / COUNT(*), 2) AS pct_same_day,
    ROUND(100.0 * SUM(CASE WHEN days_to_pay BETWEEN 1 AND 7
                            THEN 1 ELSE 0 END) / COUNT(*), 2)
        AS pct_within_7,
    ROUND(100.0 * SUM(CASE WHEN days_to_pay > 7 THEN 1 ELSE 0 END)
          / COUNT(*), 2) AS pct_after_7
FROM pay_timing;
