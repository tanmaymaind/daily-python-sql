-- Day 27: SQL Report - one monthly report a manager can be sent.
-- Same 6 questions as python_analysis.py. Money is in paise.
-- The star of the day is the monthly_report query below: one query
-- that turns raw orders into the finished 12-row report table,
-- with growth, cumulative total and share of year included.
-- It is saved as a TEMP TABLE so Q2-Q6 can reuse the same report
-- instead of recomputing it six times.

-- Clean orders: first row per order_id, amount present and > 0.
CREATE VIEW clean_orders AS
SELECT order_id, order_date, customer_id, city, category, status,
       quantity,
       CAST(ROUND(order_amount * 100) AS INTEGER) AS amount_paise,
       substr(order_date, 1, 7) AS month
FROM (
    SELECT *, ROW_NUMBER() OVER (
        PARTITION BY order_id ORDER BY rowid) AS rn
    FROM orders_raw
)
WHERE rn = 1 AND order_amount IS NOT NULL AND order_amount > 0;

-- THE REPORT QUERY. Step 1 (monthly CTE): one row per month with
-- orders, customers, units, gross, returns and net. Cancelled
-- orders are excluded - they never became sales. Gross counts
-- Delivered + Returned, net counts Delivered only.
-- Step 2: window functions add what a manager asks next - LAG for
-- month-on-month growth, running SUM for cumulative net, and
-- SUM OVER () for each month's share of the year.
CREATE TEMP TABLE monthly_report AS
WITH monthly AS (
    SELECT month,
           COUNT(*) AS orders,
           COUNT(DISTINCT customer_id) AS customers,
           SUM(quantity) AS units,
           SUM(amount_paise) AS gross,
           SUM(CASE WHEN status = 'Returned'
                    THEN amount_paise ELSE 0 END) AS returns_amt,
           SUM(CASE WHEN status = 'Delivered'
                    THEN amount_paise ELSE 0 END) AS net,
           SUM(status = 'Delivered') AS delivered_orders,
           SUM(status = 'Returned') AS returned_orders
    FROM clean_orders
    WHERE status IN ('Delivered', 'Returned')
    GROUP BY month
)
SELECT month, orders, customers, units, gross, returns_amt, net,
       delivered_orders, returned_orders,
       CAST(ROUND(1.0 * net / delivered_orders) AS INTEGER) AS aov,
       ROUND(100.0 * returned_orders / orders, 2) AS return_rate,
       ROUND(100.0 * (net - LAG(net) OVER (ORDER BY month))
             / LAG(net) OVER (ORDER BY month), 2) AS mom_pct,
       SUM(net) OVER (ORDER BY month) AS cumulative,
       ROUND(100.0 * net / SUM(net) OVER (), 2) AS share_pct
FROM monthly;

-- Q1: the finished report table, ready to send.
SELECT month, orders, customers, units, gross, returns_amt, net,
       aov, return_rate, mom_pct, cumulative, share_pct
FROM monthly_report
ORDER BY month;

-- Q2: best and worst month by net revenue.
SELECT (SELECT month FROM monthly_report ORDER BY net DESC LIMIT 1),
       (SELECT MAX(net) FROM monthly_report),
       (SELECT month FROM monthly_report ORDER BY net ASC LIMIT 1),
       (SELECT MIN(net) FROM monthly_report);

-- Q3: growth pattern - months up, biggest rise and fall, H1 vs H2.
SELECT SUM(mom_pct > 0),
       (SELECT month FROM monthly_report
         WHERE mom_pct IS NOT NULL ORDER BY mom_pct DESC LIMIT 1),
       (SELECT MAX(mom_pct) FROM monthly_report),
       (SELECT month FROM monthly_report
         WHERE mom_pct IS NOT NULL ORDER BY mom_pct ASC LIMIT 1),
       (SELECT MIN(mom_pct) FROM monthly_report),
       (SELECT SUM(net) FROM monthly_report WHERE month <= '2026-06'),
       (SELECT SUM(net) FROM monthly_report WHERE month > '2026-06')
FROM monthly_report;

-- Q4: what returns cost, worst month and worst category.
SELECT (SELECT SUM(returned_orders) FROM monthly_report),
       (SELECT SUM(orders) FROM monthly_report),
       (SELECT SUM(returns_amt) FROM monthly_report),
       (SELECT SUM(gross) FROM monthly_report),
       (SELECT month FROM monthly_report
         ORDER BY return_rate DESC LIMIT 1),
       (SELECT MAX(return_rate) FROM monthly_report),
       (SELECT category FROM clean_orders
         WHERE status IN ('Delivered', 'Returned')
         GROUP BY category
         ORDER BY 1.0 * SUM(status = 'Returned') / COUNT(*) DESC
         LIMIT 1),
       (SELECT ROUND(100.0 * SUM(status = 'Returned') / COUNT(*), 2)
         FROM clean_orders
         WHERE status IN ('Delivered', 'Returned')
         GROUP BY category
         ORDER BY 1.0 * SUM(status = 'Returned') / COUNT(*) DESC
         LIMIT 1);

-- Q5: top category of the year, and of the best month.
SELECT (SELECT category FROM clean_orders
         WHERE status = 'Delivered'
         GROUP BY category ORDER BY SUM(amount_paise) DESC LIMIT 1),
       (SELECT SUM(amount_paise) FROM clean_orders
         WHERE status = 'Delivered'
         GROUP BY category ORDER BY SUM(amount_paise) DESC LIMIT 1),
       (SELECT SUM(net) FROM monthly_report),
       (SELECT month FROM monthly_report ORDER BY net DESC LIMIT 1),
       (SELECT category FROM clean_orders
         WHERE status = 'Delivered'
           AND month = (SELECT month FROM monthly_report
                         ORDER BY net DESC LIMIT 1)
         GROUP BY category ORDER BY SUM(amount_paise) DESC LIMIT 1),
       (SELECT SUM(amount_paise) FROM clean_orders
         WHERE status = 'Delivered'
           AND month = (SELECT month FROM monthly_report
                         ORDER BY net DESC LIMIT 1)
         GROUP BY category ORDER BY SUM(amount_paise) DESC LIMIT 1),
       (SELECT MAX(net) FROM monthly_report);

-- Q6: AOV first quarter vs last quarter, customers Jan vs Dec,
-- and the cancelled orders left out of the report.
SELECT CAST(ROUND(1.0 * (SELECT SUM(net) FROM monthly_report
                          WHERE month <= '2026-03')
                   / (SELECT SUM(delivered_orders) FROM monthly_report
                       WHERE month <= '2026-03')) AS INTEGER),
       CAST(ROUND(1.0 * (SELECT SUM(net) FROM monthly_report
                          WHERE month >= '2026-10')
                   / (SELECT SUM(delivered_orders) FROM monthly_report
                       WHERE month >= '2026-10')) AS INTEGER),
       (SELECT customers FROM monthly_report WHERE month = '2026-01'),
       (SELECT customers FROM monthly_report WHERE month = '2026-12'),
       (SELECT COUNT(*) FROM clean_orders WHERE status = 'Cancelled'),
       (SELECT SUM(amount_paise) FROM clean_orders
         WHERE status = 'Cancelled');
