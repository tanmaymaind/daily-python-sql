-- Day 17 — Funnel Analysis: signup -> first order -> second order
-- (SQL / SQLite).
-- Dataset: data/users.csv — 3,040 signups of an Indian online
-- grocery app, Jan-Nov 2026, 3,000 users, 5 signup channels and 10
-- cities. Same 6 business questions as python_analysis.py — answers
-- must match the pandas run.
--
-- Cleaning (identical to the Python script), done once in the
-- `cleaned` view:
--   1. drop rows with a missing signup_date,
--   2. drop rows where the first order is dated before signup,
--   3. drop rows with a second order but no first order,
--   4. drop duplicate user_id values (keep the first row loaded).
-- Rows with a missing signup_channel are KEPT as "Unknown".
-- Note: orders are capped at 2026-11-30 in the data, so November
-- signups had the least time to reach the second order — the funnel's
-- last step is slightly censored for the newest signups, not broken.

CREATE VIEW cleaned AS
SELECT user_id, signup_date, first_order_date, second_order_date,
       city, COALESCE(signup_channel, 'Unknown') AS signup_channel,
       first_order_amount
FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY user_id
                                 ORDER BY rowid) AS rn
    FROM users
    WHERE signup_date IS NOT NULL
      AND (first_order_date IS NULL
           OR first_order_date >= signup_date)
      AND (second_order_date IS NULL
           OR first_order_date IS NOT NULL)
)
WHERE rn = 1;

-- Q1: Users at each funnel step
-- Percentages are rounded half-up from exact integers:
-- CAST((value * 10000.0 / total + 0.5) AS INTEGER) / 100.0 — the same
-- rule the Python side uses with Decimal, so both agree.
SELECT COUNT(*) AS signups,
       SUM(CASE WHEN first_order_date IS NOT NULL THEN 1 ELSE 0 END)
           AS first_orders,
       SUM(CASE WHEN second_order_date IS NOT NULL THEN 1 ELSE 0 END)
           AS second_orders,
       CAST((SUM(CASE WHEN first_order_date IS NOT NULL THEN 1 ELSE 0 END)
             * 10000.0 / COUNT(*) + 0.5) AS INTEGER) / 100.0
           AS signup_to_first_pct,
       CAST((SUM(CASE WHEN second_order_date IS NOT NULL THEN 1 ELSE 0 END)
             * 10000.0 / COUNT(*) + 0.5) AS INTEGER) / 100.0
           AS signup_to_second_pct,
       CAST((SUM(CASE WHEN second_order_date IS NOT NULL THEN 1 ELSE 0 END)
             * 10000.0
             / SUM(CASE WHEN first_order_date IS NOT NULL THEN 1 ELSE 0 END)
             + 0.5) AS INTEGER) / 100.0 AS first_to_second_pct
FROM cleaned;

-- Q2: Drop-off at each step
SELECT COUNT(*) - SUM(CASE WHEN first_order_date IS NOT NULL
                           THEN 1 ELSE 0 END) AS lost_signup_to_first,
       CAST(((COUNT(*) - SUM(CASE WHEN first_order_date IS NOT NULL
                                  THEN 1 ELSE 0 END))
             * 10000.0 / COUNT(*) + 0.5) AS INTEGER) / 100.0
           AS lost_signup_to_first_pct,
       SUM(CASE WHEN first_order_date IS NOT NULL THEN 1 ELSE 0 END)
       - SUM(CASE WHEN second_order_date IS NOT NULL THEN 1 ELSE 0 END)
           AS lost_first_to_second,
       CAST(((SUM(CASE WHEN first_order_date IS NOT NULL THEN 1 ELSE 0 END)
              - SUM(CASE WHEN second_order_date IS NOT NULL THEN 1 ELSE 0 END))
             * 10000.0
             / SUM(CASE WHEN first_order_date IS NOT NULL THEN 1 ELSE 0 END)
             + 0.5) AS INTEGER) / 100.0 AS lost_first_to_second_pct
FROM cleaned;

-- Q3: Conversion by signup channel
SELECT signup_channel,
       COUNT(*) AS signups,
       SUM(CASE WHEN first_order_date IS NOT NULL THEN 1 ELSE 0 END)
           AS first_orders,
       SUM(CASE WHEN second_order_date IS NOT NULL THEN 1 ELSE 0 END)
           AS second_orders,
       CAST((SUM(CASE WHEN first_order_date IS NOT NULL THEN 1 ELSE 0 END)
             * 10000.0 / COUNT(*) + 0.5) AS INTEGER) / 100.0
           AS signup_to_first_pct,
       CAST((SUM(CASE WHEN second_order_date IS NOT NULL THEN 1 ELSE 0 END)
             * 10000.0
             / SUM(CASE WHEN first_order_date IS NOT NULL THEN 1 ELSE 0 END)
             + 0.5) AS INTEGER) / 100.0 AS first_to_second_pct
FROM cleaned
GROUP BY signup_channel
ORDER BY signup_to_first_pct DESC;

-- Q4: Days from signup to first order (first-order users only)
-- Median of an even count is the average of the two middle values;
-- (n+1)/2 and (n+2)/2 pick exactly those rows in integer division.
WITH gaps AS (
    SELECT CAST(julianday(first_order_date) - julianday(signup_date)
                AS INTEGER) AS days
    FROM cleaned
    WHERE first_order_date IS NOT NULL
),
ordered AS (
    SELECT days,
           ROW_NUMBER() OVER (ORDER BY days) AS rn,
           COUNT(*) OVER () AS n
    FROM gaps
)
SELECT (SELECT COUNT(*) FROM gaps) AS first_order_users,
       (SELECT AVG(days) FROM ordered
        WHERE rn IN ((n + 1) / 2, (n + 2) / 2)) AS median_days,
       (SELECT MIN(days) FROM gaps) AS fastest_days,
       (SELECT MAX(days) FROM gaps) AS slowest_days;

-- Q5: First-order conversion by signup month
SELECT strftime('%Y-%m', signup_date) AS signup_month,
       COUNT(*) AS signups,
       SUM(CASE WHEN first_order_date IS NOT NULL THEN 1 ELSE 0 END)
           AS first_orders,
       CAST((SUM(CASE WHEN first_order_date IS NOT NULL THEN 1 ELSE 0 END)
             * 10000.0 / COUNT(*) + 0.5) AS INTEGER) / 100.0
           AS conversion_pct
FROM cleaned
GROUP BY signup_month
ORDER BY signup_month ASC;

-- Q5b: Best and worst signup month
WITH monthly AS (
    SELECT strftime('%Y-%m', signup_date) AS signup_month,
           COUNT(*) AS signups,
           SUM(CASE WHEN first_order_date IS NOT NULL THEN 1 ELSE 0 END)
               AS first_orders,
           CAST((SUM(CASE WHEN first_order_date IS NOT NULL
                          THEN 1 ELSE 0 END)
                 * 10000.0 / COUNT(*) + 0.5) AS INTEGER) / 100.0
               AS conversion_pct
    FROM cleaned
    GROUP BY signup_month
),
ranked AS (
    SELECT signup_month, signups, first_orders, conversion_pct,
           ROW_NUMBER() OVER (ORDER BY conversion_pct DESC) AS rn_best,
           ROW_NUMBER() OVER (ORDER BY conversion_pct ASC) AS rn_worst
    FROM monthly
)
SELECT CASE WHEN rn_best = 1 THEN 'Best' ELSE 'Worst' END AS which,
       signup_month, signups, first_orders, conversion_pct
FROM ranked
WHERE rn_best = 1 OR rn_worst = 1
ORDER BY rn_best ASC;

-- Q6: First-order amount — repeaters vs one-time buyers
SELECT COUNT(*) AS repeaters,
       CAST((SUM(first_order_amount) * 100.0 / COUNT(*) + 0.5)
            AS INTEGER) / 100.0 AS avg_first_order
FROM cleaned
WHERE second_order_date IS NOT NULL;

SELECT COUNT(*) AS one_time_buyers,
       CAST((SUM(first_order_amount) * 100.0 / COUNT(*) + 0.5)
            AS INTEGER) / 100.0 AS avg_first_order
FROM cleaned
WHERE first_order_date IS NOT NULL
  AND second_order_date IS NULL;
