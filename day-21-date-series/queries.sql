-- Day 21 — Date Series: Missing Dates (SQL / SQLite).
-- Dataset: data/orders.csv — 1,682 orders of an Indian general
-- (kirana) store, 1 Jan – 31 Mar 2026 (90 days), 8 cities,
-- 5 categories. Same 6 business questions as python_analysis.py —
-- answers must match the pandas run.
--
-- Cleaning (identical to the Python script), done once in the
-- `cleaned` view:
--   1. drop rows with a missing order_date,
--   2. drop rows with a missing amount,
--   3. drop rows with amount <= 0 (negative and zero amounts are wrong
--      entries, not real orders),
--   4. drop duplicate order_id values (keep the first row loaded).
-- The daily series is built on a complete calendar (recursive CTE):
-- days with no orders count as Rs. 0 revenue, they are NOT skipped.
-- That calendar is the whole point of the day — a plain GROUP BY
-- order_date would silently drop the 19 zero-sale days.

CREATE VIEW cleaned AS
SELECT order_id, order_date, amount, city, category
FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY order_id
                                 ORDER BY rowid) AS rn
    FROM orders
    WHERE order_date IS NOT NULL
      AND amount IS NOT NULL
      AND amount > 0
)
WHERE rn = 1;

CREATE VIEW calendar AS
WITH RECURSIVE days(sale_date) AS (
    SELECT DATE('2026-01-01')
    UNION ALL
    SELECT DATE(sale_date, '+1 day') FROM days
    WHERE sale_date < '2026-03-31'
)
SELECT sale_date FROM days;

CREATE VIEW daily AS
SELECT c.sale_date AS sale_date,
       COALESCE(SUM(CAST(o.amount AS INTEGER)), 0) AS revenue
FROM calendar c
LEFT JOIN cleaned o ON o.order_date = c.sale_date
GROUP BY c.sale_date;

-- Q1: overview — total revenue, calendar days, sale days, zero-sale
-- days, true daily average (all 90 days) vs naive average (sale days
-- only), best day, worst day that had sales.
SELECT
  (SELECT SUM(revenue) FROM daily) AS total,
  (SELECT COUNT(*) FROM daily) AS n_days,
  (SELECT COUNT(*) FROM daily WHERE revenue > 0) AS days_with_sales,
  (SELECT COUNT(*) FROM daily WHERE revenue = 0) AS zero_days,
  ROUND(100.0 * (SELECT COUNT(*) FROM daily WHERE revenue = 0) /
        (SELECT COUNT(*) FROM daily), 2) AS pct_zero,
  ROUND((SELECT SUM(revenue) FROM daily) * 1.0 /
        (SELECT COUNT(*) FROM daily), 2) AS avg_true,
  ROUND((SELECT SUM(revenue) FROM daily) * 1.0 /
        (SELECT COUNT(*) FROM daily WHERE revenue > 0), 2) AS avg_naive,
  (SELECT sale_date FROM daily ORDER BY revenue DESC, sale_date ASC
   LIMIT 1) AS best_day,
  (SELECT MAX(revenue) FROM daily) AS best_rev,
  (SELECT sale_date FROM daily WHERE revenue > 0
   ORDER BY revenue ASC, sale_date ASC LIMIT 1) AS worst_day,
  (SELECT MIN(revenue) FROM daily WHERE revenue > 0) AS worst_rev;

-- Q2: zero-sale days by weekday — how many days of each weekday had
-- no sales, out of how many days of that weekday in the quarter.
-- strftime('%w') gives 0=Sunday .. 6=Saturday.
SELECT CAST(strftime('%w', sale_date) AS INTEGER) AS wd,
       SUM(CASE WHEN revenue = 0 THEN 1 ELSE 0 END) AS n_zero,
       COUNT(*) AS n_days
FROM daily
GROUP BY wd;

-- Q3: zero-sale streaks — gaps-and-islands: a new group starts
-- whenever the zero/non-zero flag flips, so each maximal run of
-- zero days is one group. Report how many streaks there are and
-- the longest one with its dates.
WITH flagged AS (
    SELECT sale_date,
           CASE WHEN revenue = 0 THEN 1 ELSE 0 END AS is_zero
    FROM daily
),
grp AS (
    SELECT sale_date, is_zero,
           ROW_NUMBER() OVER (ORDER BY sale_date)
           - ROW_NUMBER() OVER (PARTITION BY is_zero
                                ORDER BY sale_date) AS grp_id
    FROM flagged
),
streaks AS (
    SELECT MIN(sale_date) AS start_day,
           MAX(sale_date) AS end_day,
           COUNT(*) AS len
    FROM grp
    WHERE is_zero = 1
    GROUP BY grp_id
)
SELECT
  (SELECT COUNT(*) FROM streaks) AS n_streaks,
  (SELECT len FROM streaks
   ORDER BY len DESC, start_day ASC LIMIT 1) AS longest_len,
  (SELECT start_day FROM streaks
   ORDER BY len DESC, start_day ASC LIMIT 1) AS longest_start,
  (SELECT end_day FROM streaks
   ORDER BY len DESC, start_day ASC LIMIT 1) AS longest_end;

-- Q4: the same calendar view, month by month — calendar days, sale
-- days, zero days, revenue, true daily average vs naive average.
SELECT strftime('%Y-%m', sale_date) AS month,
       COUNT(*) AS cal_days,
       SUM(CASE WHEN revenue > 0 THEN 1 ELSE 0 END) AS sale_days,
       SUM(CASE WHEN revenue = 0 THEN 1 ELSE 0 END) AS zero_days,
       SUM(revenue) AS revenue,
       ROUND(SUM(revenue) * 1.0 / COUNT(*), 2) AS avg_true,
       ROUND(SUM(revenue) * 1.0 /
             SUM(CASE WHEN revenue > 0 THEN 1 ELSE 0 END), 2)
         AS avg_naive
FROM daily
GROUP BY month
ORDER BY month;

-- Q5: what the missing days cost — if the zero-sale days had earned
-- the average sale-day revenue, how much extra revenue would that
-- be, and what share of the quarter's actual revenue is that?
-- The percentage is computed from the rounded potential, exactly
-- like the Python script.
WITH p AS (
    SELECT ROUND((SELECT COUNT(*) FROM daily WHERE revenue = 0) *
                 (SELECT SUM(revenue) FROM daily) * 1.0 /
                 (SELECT COUNT(*) FROM daily WHERE revenue > 0), 2)
             AS potential,
           (SELECT SUM(revenue) FROM daily) AS total
)
SELECT
  (SELECT COUNT(*) FROM daily WHERE revenue = 0) AS zero_days,
  potential,
  ROUND(100.0 * potential / total, 2) AS potential_pct
FROM p;

-- Q6: the day after a zero-sale day — of the days that follow a
-- zero day, how many had sales, and what did they average, vs the
-- average sale day? LAG over the calendar gives each day its
-- previous day's revenue; the first day has no previous day.
WITH lagged AS (
    SELECT sale_date, revenue,
           LAG(revenue) OVER (ORDER BY sale_date) AS prev_rev
    FROM daily
)
SELECT
  (SELECT COUNT(*) FROM daily WHERE revenue = 0) AS zero_days,
  (SELECT COUNT(*) FROM lagged
   WHERE prev_rev = 0 AND revenue > 0) AS n_after,
  ROUND((SELECT AVG(revenue) FROM lagged
         WHERE prev_rev = 0 AND revenue > 0), 2) AS after_avg,
  ROUND((SELECT SUM(revenue) FROM daily) * 1.0 /
        (SELECT COUNT(*) FROM daily WHERE revenue > 0), 2) AS avg_naive;
