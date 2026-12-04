-- Day 16 — Cohort Thinking: online grocery store (SQL / SQLite).
-- Dataset: data/orders.csv — 1,555 orders from 1,000 customers, Jan-Nov
-- 2026. A cohort is the month of a customer's first order. Same 6
-- business questions as python_analysis.py — answers must match the
-- pandas run.
--
-- Cleaning (identical to the Python script), done once in the
-- `cleaned` view:
--   1. drop rows with a missing amount,
--   2. drop rows with amount <= 0,
--   3. drop duplicate order_id values (keep the first row loaded).
-- Rows with a missing city are KEPT — the city is not needed here.
-- A customer's orders are numbered by date (ties keep load order),
-- so rn = 1 is the first order, rn = 2 the second.
-- Note: later orders are capped at 2026-11-30 in the data, so the
-- newest cohorts had almost no time to repeat yet — Q5 only compares
-- mature cohorts (Jan-Aug 2026, 3+ months to repeat).

CREATE VIEW cleaned AS
SELECT order_id, customer_id, order_date, city, category, amount
FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY order_id
                                 ORDER BY rowid) AS rn
    FROM orders
    WHERE amount IS NOT NULL AND amount > 0
)
WHERE rn = 1;

CREATE VIEW numbered AS
SELECT *, ROW_NUMBER() OVER (PARTITION BY customer_id
                             ORDER BY order_date, rowid) AS rn
FROM cleaned;

CREATE VIEW per_customer AS
SELECT customer_id,
       COUNT(*) AS orders,
       MIN(order_date) AS first_date,
       MAX(CASE WHEN rn = 2 THEN order_date END) AS second_date,
       MAX(CASE WHEN rn = 1 THEN category END) AS first_category,
       strftime('%Y-%m', MIN(order_date)) AS cohort
FROM numbered
GROUP BY customer_id;

-- Q1: How many customers came back?
-- Percentages and averages are rounded half-up from exact integers:
-- CAST((value * 100.0 / total + 0.5) AS INTEGER) / 100.0 — the same
-- rule the Python side uses with Decimal, so both agree.
SELECT COUNT(*) AS customers,
       SUM(CASE WHEN orders = 1 THEN 1 ELSE 0 END) AS one_and_done,
       SUM(CASE WHEN orders >= 2 THEN 1 ELSE 0 END) AS came_back,
       CAST((SUM(CASE WHEN orders >= 2 THEN 1 ELSE 0 END)
             * 10000.0 / COUNT(*) + 0.5) AS INTEGER) / 100.0
           AS repeat_rate_pct,
       (SELECT COUNT(*) FROM cleaned) AS total_orders,
       (SELECT SUM(amount) FROM cleaned) AS total_revenue,
       CAST(((SELECT COUNT(*) FROM cleaned) * 100.0 / COUNT(*) + 0.5)
            AS INTEGER) / 100.0 AS avg_orders_per_customer
FROM per_customer;

-- Q2: Repeat rate by first-order month (cohort)
SELECT cohort,
       COUNT(*) AS customers,
       SUM(CASE WHEN orders >= 2 THEN 1 ELSE 0 END) AS repeaters,
       CAST((SUM(CASE WHEN orders >= 2 THEN 1 ELSE 0 END)
             * 10000.0 / COUNT(*) + 0.5) AS INTEGER) / 100.0
           AS repeat_rate_pct
FROM per_customer
GROUP BY cohort
ORDER BY cohort ASC;

-- Q3: Days from first order to second order (repeaters only)
-- Median of an even count is the average of the two middle values;
-- (n+1)/2 and (n+2)/2 pick exactly those rows in integer division.
WITH gaps AS (
    SELECT CAST(julianday(second_date) - julianday(first_date)
                AS INTEGER) AS days
    FROM per_customer
    WHERE orders >= 2
),
ordered AS (
    SELECT days,
           ROW_NUMBER() OVER (ORDER BY days) AS rn,
           COUNT(*) OVER () AS n
    FROM gaps
)
SELECT (SELECT COUNT(*) FROM gaps) AS repeaters,
       (SELECT MIN(days) FROM gaps) AS fastest_days,
       (SELECT MAX(days) FROM gaps) AS slowest_days,
       (SELECT AVG(days) FROM ordered
        WHERE rn IN ((n + 1) / 2, (n + 2) / 2)) AS median_days;

-- Q4: Revenue — first orders vs repeat orders
SELECT SUM(CASE WHEN rn = 1 THEN amount ELSE 0 END) AS first_revenue,
       SUM(CASE WHEN rn > 1 THEN amount ELSE 0 END) AS repeat_revenue,
       CAST((SUM(CASE WHEN rn > 1 THEN amount ELSE 0 END)
             * 10000.0 / SUM(amount) + 0.5) AS INTEGER) / 100.0
           AS repeat_share_pct
FROM numbered;

-- Q5: Best and worst cohort (mature cohorts only, Jan-Aug 2026)
WITH cohort_summary AS (
    SELECT cohort,
           COUNT(*) AS customers,
           SUM(CASE WHEN orders >= 2 THEN 1 ELSE 0 END) AS repeaters,
           CAST((SUM(CASE WHEN orders >= 2 THEN 1 ELSE 0 END)
                 * 10000.0 / COUNT(*) + 0.5) AS INTEGER) / 100.0
               AS repeat_rate_pct
    FROM per_customer
    WHERE cohort BETWEEN '2026-01' AND '2026-08'
    GROUP BY cohort
),
ranked AS (
    SELECT cohort, customers, repeaters, repeat_rate_pct,
           ROW_NUMBER() OVER (ORDER BY repeat_rate_pct DESC) AS rn_best,
           ROW_NUMBER() OVER (ORDER BY repeat_rate_pct ASC) AS rn_worst
    FROM cohort_summary
)
SELECT CASE WHEN rn_best = 1 THEN 'Best' ELSE 'Worst' END AS which,
       cohort, customers, repeaters, repeat_rate_pct
FROM ranked
WHERE rn_best = 1 OR rn_worst = 1
ORDER BY rn_best ASC;

-- Q6: Repeat rate by first-order category
SELECT first_category,
       COUNT(*) AS customers,
       SUM(CASE WHEN orders >= 2 THEN 1 ELSE 0 END) AS repeaters,
       CAST((SUM(CASE WHEN orders >= 2 THEN 1 ELSE 0 END)
             * 10000.0 / COUNT(*) + 0.5) AS INTEGER) / 100.0
           AS repeat_rate_pct
FROM per_customer
GROUP BY first_category
ORDER BY repeat_rate_pct DESC;
