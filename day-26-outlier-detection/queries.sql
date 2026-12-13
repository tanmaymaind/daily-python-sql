-- Day 26: Outlier Detection with the IQR method (SQLite).
-- Same 6 questions as python_analysis.py. Money is in paise.
-- SQLite has no percentile function, so the quartiles are built by
-- hand with the same linear-interpolation formula pandas uses:
-- position = p * (n - 1), then interpolate between the two
-- neighbouring sorted values.

-- Clean orders: first row per order_id, amount present and > 0.
-- Outliers stay in - finding them is the point.
CREATE VIEW clean_orders AS
SELECT order_id, order_date, city, category, payment_method,
       quantity,
       CAST(ROUND(unit_price * 100) AS INTEGER) AS unit_paise,
       CAST(ROUND(order_amount * 100) AS INTEGER) AS amount_paise,
       quantity * CAST(ROUND(unit_price * 100) AS INTEGER)
           AS expected_paise
FROM (
    SELECT *, ROW_NUMBER() OVER (
        PARTITION BY order_id ORDER BY rowid) AS rn
    FROM orders_raw
)
WHERE rn = 1 AND order_amount IS NOT NULL AND order_amount > 0;

-- Ranked amounts for the quartile interpolation. TEMP TABLE, not a
-- VIEW: as a view SQLite re-ran the ranking for every single row
-- and the script took minutes instead of a second.
CREATE TEMP TABLE ranked AS
SELECT amount_paise,
       ROW_NUMBER() OVER (ORDER BY amount_paise) AS rn,
       COUNT(*) OVER () AS n
FROM clean_orders;

-- Q1: Q1, median, Q3, IQR and the 1.5 x IQR fences (in paise).
CREATE TEMP TABLE quartiles AS
WITH pos AS (
    SELECT 0.25 * (MAX(n) - 1) AS p25,
           0.50 * (MAX(n) - 1) AS p50,
           0.75 * (MAX(n) - 1) AS p75
    FROM ranked
),
vals AS (
    SELECT
        (SELECT amount_paise FROM ranked
          WHERE rn = CAST(p25 AS INTEGER) + 1)
        + (p25 - CAST(p25 AS INTEGER)) *
        ((SELECT amount_paise FROM ranked
           WHERE rn = CAST(p25 AS INTEGER) + 2)
         - (SELECT amount_paise FROM ranked
             WHERE rn = CAST(p25 AS INTEGER) + 1)) AS q1,
        (SELECT amount_paise FROM ranked
          WHERE rn = CAST(p50 AS INTEGER) + 1)
        + (p50 - CAST(p50 AS INTEGER)) *
        ((SELECT amount_paise FROM ranked
           WHERE rn = CAST(p50 AS INTEGER) + 2)
         - (SELECT amount_paise FROM ranked
             WHERE rn = CAST(p50 AS INTEGER) + 1)) AS median,
        (SELECT amount_paise FROM ranked
          WHERE rn = CAST(p75 AS INTEGER) + 1)
        + (p75 - CAST(p75 AS INTEGER)) *
        ((SELECT amount_paise FROM ranked
           WHERE rn = CAST(p75 AS INTEGER) + 2)
         - (SELECT amount_paise FROM ranked
             WHERE rn = CAST(p75 AS INTEGER) + 1)) AS q3
    FROM pos
)
SELECT q1, median, q3, q3 - q1 AS iqr,
       q1 - 1.5 * (q3 - q1) AS lower_fence,
       q3 + 1.5 * (q3 - q1) AS upper_fence
FROM vals;

SELECT q1, median, q3, iqr, lower_fence, upper_fence FROM quartiles;

-- Flagged orders, reused by Q2-Q6.
CREATE TEMP VIEW flagged AS
SELECT c.*,
       CASE WHEN c.amount_paise < q.lower_fence
              OR c.amount_paise > q.upper_fence
            THEN 1 ELSE 0 END AS is_outlier,
       CASE WHEN c.amount_paise = c.expected_paise
            THEN 1 ELSE 0 END AS matches
FROM clean_orders c CROSS JOIN quartiles q;

-- Q2: how many outliers, and how much money sits in them?
SELECT COUNT(*) AS clean_orders,
       SUM(is_outlier) AS outliers,
       SUM(amount_paise) AS total_paise,
       SUM(CASE WHEN is_outlier = 1 THEN amount_paise ELSE 0 END)
           AS outlier_paise,
       SUM(CASE WHEN amount_paise > (SELECT upper_fence FROM quartiles)
                THEN 1 ELSE 0 END) AS high_outliers,
       SUM(CASE WHEN amount_paise < (SELECT lower_fence FROM quartiles)
                THEN 1 ELSE 0 END) AS low_outliers
FROM flagged;

-- Q3: average order value with and without outliers (paise).
SELECT SUM(amount_paise) * 1.0 / COUNT(*) AS aov_all,
       SUM(CASE WHEN is_outlier = 0 THEN amount_paise ELSE 0 END) * 1.0
           / SUM(CASE WHEN is_outlier = 0 THEN 1 ELSE 0 END)
           AS aov_normal
FROM flagged;

-- Q4: genuine bulk vs suspect among the flagged orders.
SELECT SUM(matches) AS genuine_count,
       SUM(CASE WHEN matches = 1 THEN amount_paise ELSE 0 END)
           AS genuine_paise,
       SUM(1 - matches) AS suspect_count,
       SUM(CASE WHEN matches = 0 THEN amount_paise ELSE 0 END)
           AS suspect_claimed,
       SUM(CASE WHEN matches = 0 THEN expected_paise ELSE 0 END)
           AS suspect_expected
FROM flagged
WHERE is_outlier = 1;

-- Q5: every mismatched order, flagged or not (incl. tiny ones).
SELECT COUNT(*) AS bad_count,
       SUM(amount_paise) AS claimed_paise,
       SUM(expected_paise) AS expected_paise,
       SUM(CASE WHEN amount_paise < 1000 THEN 1 ELSE 0 END)
           AS tiny_count,
       (SELECT SUM(amount_paise) FROM flagged) AS total_paise
FROM flagged
WHERE matches = 0;

-- Q6: outliers by category under one global fence.
SELECT category, SUM(is_outlier) AS outliers, COUNT(*) AS orders
FROM flagged
GROUP BY category
ORDER BY SUM(is_outlier) * 1.0 / COUNT(*) DESC;

-- The 5 biggest flagged orders.
SELECT order_id, category, quantity, unit_paise, expected_paise,
       amount_paise, matches
FROM flagged
WHERE is_outlier = 1
ORDER BY amount_paise DESC
LIMIT 5;
