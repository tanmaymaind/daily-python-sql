-- Day 25 - A/B Test basics (SQL / SQLite)
-- Business question: we showed half our visitors the old checkout
-- page (Group A) and half a new one (Group B) in November 2026 -
-- did the new page really get more people to order, or could the
-- difference just be luck?
-- Table loaded by sql_analysis.py: experiment_raw (every column
-- TEXT, exactly as in the CSV).
-- A clean row is the first row per user_id, group A or B after
-- TRIM/UPPER, converted 0 or 1, amount > 0 when converted = 1,
-- and no amount when converted = 0. Money is counted in paise
-- (integers), percentages are rounded half-up to 2 decimals -
-- both match python_analysis.py exactly.
-- SQLite has sqrt() but no erf(), so Q3 returns z and the 95%
-- confidence interval from SQL, and sql_analysis.py turns z into
-- the p-value with the same erf formula as the pandas script.

-- Setup: clean users only
CREATE VIEW users_clean AS
SELECT user_id, visit_date, city, device,
       UPPER(TRIM(group_assigned)) AS grp,
       CAST(converted AS INTEGER) AS converted,
       CAST(ROUND(COALESCE(CAST(NULLIF(order_amount, '') AS REAL), 0)
                  * 100) AS INTEGER) AS amount_paise
FROM (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY user_id
                              ORDER BY rowid) AS rn
    FROM experiment_raw
)
WHERE rn = 1
  AND UPPER(TRIM(group_assigned)) IN ('A', 'B')
  AND converted IN ('0', '1')
  AND NOT (converted = '1'
           AND NOT COALESCE(
               CAST(NULLIF(order_amount, '') AS REAL) > 0, 0))
  AND NOT (converted = '0'
           AND COALESCE(
               CAST(NULLIF(order_amount, '') AS REAL) > 0, 0));

-- Setup 2: one row per group - users, conversions, rate, revenue
CREATE VIEW group_stats AS
SELECT grp,
       COUNT(*) AS n,
       SUM(converted) AS conv,
       1.0 * SUM(converted) / COUNT(*) AS rate,
       SUM(amount_paise) AS paise
FROM users_clean
GROUP BY grp;

-- Q1: groups overview
SELECT (SELECT COUNT(*) FROM experiment_raw) AS raw_rows,
       (SELECT COUNT(*) FROM users_clean) AS clean_users,
       a.n, a.conv,
       printf('%.2f', CAST(10000.0 * a.conv / a.n + 0.5 AS INTEGER)
                      / 100.0),
       b.n, b.conv,
       printf('%.2f', CAST(10000.0 * b.conv / b.n + 0.5 AS INTEGER)
                      / 100.0)
FROM (SELECT * FROM group_stats WHERE grp = 'A') a,
     (SELECT * FROM group_stats WHERE grp = 'B') b;

-- Q2: difference in percentage points and relative lift
SELECT printf('%.2f', (b.rate - a.rate) * 100),
       printf('%.2f', (b.rate / a.rate - 1) * 100)
FROM (SELECT * FROM group_stats WHERE grp = 'A') a,
     (SELECT * FROM group_stats WHERE grp = 'B') b;

-- Q3: two-proportion z-test and 95% CI for the difference.
-- z uses the pooled rate; the CI uses the unpooled standard error.
SELECT printf('%.2f', z),
       printf('%.2f', diff_pp - 1.96 * se_diff * 100),
       printf('%.2f', diff_pp + 1.96 * se_diff * 100),
       z
FROM (
    SELECT (b.rate - a.rate) AS diff,
           (b.rate - a.rate) * 100 AS diff_pp,
           (b.rate - a.rate)
               / sqrt(((a.conv + b.conv) * 1.0 / (a.n + b.n))
                      * (1 - (a.conv + b.conv) * 1.0 / (a.n + b.n))
                      * (1.0 / a.n + 1.0 / b.n)) AS z,
           sqrt(a.rate * (1 - a.rate) / a.n
                + b.rate * (1 - b.rate) / b.n) AS se_diff
    FROM (SELECT * FROM group_stats WHERE grp = 'A') a,
         (SELECT * FROM group_stats WHERE grp = 'B') b
);

-- Q4: money - revenue per visitor, average order value, totals
-- (paise, rounded half-up the same way as the pandas script)
SELECT CAST(1.0 * a.paise / a.n + 0.5 AS INTEGER),
       CAST(1.0 * b.paise / b.n + 0.5 AS INTEGER),
       CAST(1.0 * a.paise / a.conv + 0.5 AS INTEGER),
       CAST(1.0 * b.paise / b.conv + 0.5 AS INTEGER),
       a.paise, b.paise
FROM (SELECT * FROM group_stats WHERE grp = 'A') a,
     (SELECT * FROM group_stats WHERE grp = 'B') b;

-- Q5: conversion by device and group
SELECT device, grp, SUM(converted), COUNT(*),
       printf('%.2f', CAST(10000.0 * SUM(converted) / COUNT(*) + 0.5
                           AS INTEGER) / 100.0)
FROM users_clean
GROUP BY device, grp
ORDER BY device, grp;

-- Q6: conversion by city and group
SELECT city, grp, SUM(converted), COUNT(*),
       printf('%.2f', CAST(10000.0 * SUM(converted) / COUNT(*) + 0.5
                           AS INTEGER) / 100.0)
FROM users_clean
GROUP BY city, grp
ORDER BY city, grp;
