-- Day 19 — Rolling Average: 7-Day Rolling Revenue (SQL / SQLite).
-- Dataset: data/orders.csv — 2,555 orders of an Indian online grocery
-- store, 1 Jan – 29 Jun 2026 (180 days), 10 cities, 5 categories.
-- Same 6 business questions as python_analysis.py — answers must match
-- the pandas run.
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
-- The 7-day rolling average is AVG(revenue) over the current row and
-- the 6 preceding calendar days — the first 6 days have no rolling
-- value (rn < 7).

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
    WHERE sale_date < '2026-06-29'
)
SELECT sale_date FROM days;

CREATE VIEW daily AS
SELECT c.sale_date AS sale_date,
       COALESCE(SUM(CAST(o.amount AS INTEGER)), 0) AS revenue
FROM calendar c
LEFT JOIN cleaned o ON o.order_date = c.sale_date
GROUP BY c.sale_date;

CREATE VIEW rolling AS
SELECT sale_date,
       revenue,
       ROW_NUMBER() OVER (ORDER BY sale_date) AS rn,
       CASE WHEN ROW_NUMBER() OVER (ORDER BY sale_date) >= 7
            THEN ROUND(AVG(revenue) OVER (ORDER BY sale_date
                         ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 2)
       END AS rolling_avg
FROM daily;

-- Q1: overview — total revenue, days, days with sales, zero-sale days,
-- average daily revenue, best day, worst day that had sales.
SELECT
  (SELECT SUM(revenue) FROM daily) AS total,
  (SELECT COUNT(*) FROM daily) AS n_days,
  (SELECT COUNT(*) FROM daily WHERE revenue > 0) AS days_with_sales,
  (SELECT COUNT(*) FROM daily WHERE revenue = 0) AS zero_days,
  ROUND((SELECT SUM(revenue) FROM daily) * 1.0 /
        (SELECT COUNT(*) FROM daily), 2) AS avg_daily,
  (SELECT sale_date FROM daily ORDER BY revenue DESC, sale_date ASC
   LIMIT 1) AS best_day,
  (SELECT MAX(revenue) FROM daily) AS best_rev,
  (SELECT sale_date FROM daily WHERE revenue > 0
   ORDER BY revenue ASC, sale_date ASC LIMIT 1) AS worst_day,
  (SELECT MIN(revenue) FROM daily WHERE revenue > 0) AS worst_rev;

-- Q2: 7-day rolling average — first full week vs last week, change.
SELECT
  (SELECT rolling_avg FROM rolling WHERE rn = 7) AS first_roll,
  (SELECT rolling_avg FROM rolling WHERE rn = 180) AS last_roll,
  ROUND((SELECT rolling_avg FROM rolling WHERE rn = 180) -
        (SELECT rolling_avg FROM rolling WHERE rn = 7), 2) AS roll_change,
  ROUND(100.0 * ((SELECT rolling_avg FROM rolling WHERE rn = 180) -
                 (SELECT rolling_avg FROM rolling WHERE rn = 7)) /
        (SELECT rolling_avg FROM rolling WHERE rn = 7), 2)
    AS roll_change_pct;

-- Q3: daily vs its own trend — days above the rolling average, and the
-- biggest single-day spike above the trend.
SELECT
  (SELECT COUNT(*) FROM rolling
   WHERE rolling_avg IS NOT NULL AND revenue > rolling_avg) AS n_above,
  (SELECT COUNT(*) FROM rolling WHERE rolling_avg IS NOT NULL)
    AS n_rolling_days,
  ROUND(100.0 * (SELECT COUNT(*) FROM rolling
                 WHERE rolling_avg IS NOT NULL
                   AND revenue > rolling_avg) /
        (SELECT COUNT(*) FROM rolling WHERE rolling_avg IS NOT NULL), 2)
    AS pct_above,
  (SELECT sale_date FROM rolling WHERE rolling_avg IS NOT NULL
   ORDER BY (revenue - rolling_avg) DESC, sale_date ASC LIMIT 1)
    AS spike_day,
  (SELECT revenue FROM rolling WHERE rolling_avg IS NOT NULL
   ORDER BY (revenue - rolling_avg) DESC, sale_date ASC LIMIT 1)
    AS spike_daily,
  (SELECT rolling_avg FROM rolling WHERE rolling_avg IS NOT NULL
   ORDER BY (revenue - rolling_avg) DESC, sale_date ASC LIMIT 1)
    AS spike_roll,
  ROUND((SELECT MAX(revenue - rolling_avg) FROM rolling
         WHERE rolling_avg IS NOT NULL), 2) AS spike_diff;

-- Q4: best and worst 7-day windows (rolling average, end date).
SELECT
  (SELECT sale_date FROM rolling WHERE rolling_avg IS NOT NULL
   ORDER BY rolling_avg DESC, sale_date ASC LIMIT 1) AS best_win_day,
  (SELECT MAX(rolling_avg) FROM rolling) AS best_win_val,
  (SELECT sale_date FROM rolling WHERE rolling_avg IS NOT NULL
   ORDER BY rolling_avg ASC, sale_date ASC LIMIT 1) AS worst_win_day,
  (SELECT MIN(rolling_avg) FROM rolling) AS worst_win_val;

-- Q5: weekend vs weekday — average daily revenue and weekend share.
SELECT
  ROUND(AVG(CASE WHEN strftime('%w', sale_date) IN ('0', '6')
            THEN revenue END), 2) AS wknd_avg,
  ROUND(AVG(CASE WHEN strftime('%w', sale_date) NOT IN ('0', '6')
            THEN revenue END), 2) AS wkday_avg,
  ROUND(100.0 * SUM(CASE WHEN strftime('%w', sale_date) IN ('0', '6')
                     THEN revenue ELSE 0 END) /
        SUM(revenue), 2) AS wknd_share
FROM daily;

CREATE VIEW skip_rolling AS
SELECT sale_date,
       revenue,
       ROW_NUMBER() OVER (ORDER BY sale_date) AS rn2,
       CASE WHEN ROW_NUMBER() OVER (ORDER BY sale_date) >= 7
            THEN ROUND(AVG(revenue) OVER (ORDER BY sale_date
                         ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 2)
       END AS skip_avg
FROM daily
WHERE revenue > 0;

-- Q6: what zero-sale days do to the trend — the rolling average two
-- ways: counting zero days as Rs. 0 (rolling_avg) vs skipping them
-- (skip_avg, rolling over order-days only). Compare the two series on
-- every day where both exist; report how often skipping overstates the
-- trend, the biggest overstatement, and whether they agree at the end.
SELECT
  (SELECT COUNT(*) FROM daily WHERE revenue = 0) AS zero_days,
  (SELECT COUNT(*) FROM rolling r JOIN skip_rolling s
   ON r.sale_date = s.sale_date
   WHERE r.rolling_avg IS NOT NULL AND s.skip_avg IS NOT NULL)
    AS n_compared,
  (SELECT COUNT(*) FROM rolling r JOIN skip_rolling s
   ON r.sale_date = s.sale_date
   WHERE r.rolling_avg IS NOT NULL AND s.skip_avg IS NOT NULL
     AND s.skip_avg > r.rolling_avg) AS n_gap_days,
  (SELECT r.sale_date FROM rolling r JOIN skip_rolling s
   ON r.sale_date = s.sale_date
   WHERE r.rolling_avg IS NOT NULL AND s.skip_avg IS NOT NULL
   ORDER BY (s.skip_avg - r.rolling_avg) DESC, r.sale_date ASC
   LIMIT 1) AS max_gap_day,
  (SELECT s.skip_avg FROM rolling r JOIN skip_rolling s
   ON r.sale_date = s.sale_date
   WHERE r.rolling_avg IS NOT NULL AND s.skip_avg IS NOT NULL
   ORDER BY (s.skip_avg - r.rolling_avg) DESC, r.sale_date ASC
   LIMIT 1) AS skip_at_max,
  (SELECT r.rolling_avg FROM rolling r JOIN skip_rolling s
   ON r.sale_date = s.sale_date
   WHERE r.rolling_avg IS NOT NULL AND s.skip_avg IS NOT NULL
   ORDER BY (s.skip_avg - r.rolling_avg) DESC, r.sale_date ASC
   LIMIT 1) AS cal_at_max,
  ROUND((SELECT MAX(s.skip_avg - r.rolling_avg)
         FROM rolling r JOIN skip_rolling s ON r.sale_date = s.sale_date
         WHERE r.rolling_avg IS NOT NULL AND s.skip_avg IS NOT NULL), 2)
    AS max_gap,
  (SELECT rolling_avg FROM rolling WHERE rn = 180) AS last_roll,
  (SELECT skip_avg FROM skip_rolling
   WHERE rn2 = (SELECT COUNT(*) FROM daily WHERE revenue > 0))
    AS skip_last;
