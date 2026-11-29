-- Day 12 — UNION and duplicates: merging two city sales files (SQL / SQLite).
-- Same 6 business questions as python_analysis.py. Views `valid` and
-- `cleaned` are created by sql_analysis.py so every query below can use them.
-- `valid` = both files stacked (UNION ALL) minus rows with a missing amount
-- or amount <= 0. `cleaned` = `valid` deduplicated on order_id, keeping the
-- first row (Mumbai file first, then Pune — same order as pandas concat).

-- Q1: rows in each file, and the UNION ALL total
SELECT 'Mumbai' AS file, COUNT(*) AS rows FROM sales WHERE source_file = 'mumbai'
UNION ALL
SELECT 'Pune', COUNT(*) FROM sales WHERE source_file = 'pune'
UNION ALL
SELECT 'UNION ALL total', COUNT(*) FROM sales;

-- Q2: how many order_ids appear more than once, and how many extra rows?
SELECT COUNT(*) AS duplicated_order_ids,
       (SELECT COUNT(*) FROM valid) - (SELECT COUNT(DISTINCT order_id) FROM valid) AS extra_rows,
       (SELECT MAX(c) FROM (SELECT COUNT(*) AS c FROM valid GROUP BY order_id)) AS max_times_one_order_appears
FROM (SELECT order_id FROM valid GROUP BY order_id HAVING COUNT(*) > 1);

-- Q3: UNION vs UNION ALL — unique orders after dedupe
SELECT (SELECT COUNT(*) FROM valid) AS union_all_rows,
       (SELECT COUNT(*) FROM (
           SELECT order_id, order_date, customer_name, product, category, city, quantity, unit_price, amount
           FROM valid
           UNION
           SELECT order_id, order_date, customer_name, product, category, city, quantity, unit_price, amount
           FROM valid
       )) AS union_rows_exact_dedupe,
       (SELECT COUNT(*) FROM cleaned) AS unique_orders_by_order_id;

-- Q4: how much revenue was double-counted?
SELECT (SELECT SUM(amount) FROM valid) AS raw_total_revenue,
       (SELECT SUM(amount) FROM cleaned) AS real_revenue,
       (SELECT SUM(amount) FROM valid) - (SELECT SUM(amount) FROM cleaned) AS double_counted_revenue,
       ROUND(100.0 * ((SELECT SUM(amount) FROM valid) - (SELECT SUM(amount) FROM cleaned))
             / (SELECT SUM(amount) FROM valid), 2) AS double_counted_pct;

-- Q5: revenue by city, raw vs clean
SELECT r.city,
       r.raw_revenue,
       c.clean_revenue,
       r.raw_revenue - c.clean_revenue AS double_counted
FROM (SELECT city, SUM(amount) AS raw_revenue FROM valid GROUP BY city) r
JOIN (SELECT city, SUM(amount) AS clean_revenue FROM cleaned GROUP BY city) c
  ON r.city = c.city
ORDER BY c.clean_revenue DESC;

-- Q6: duplicate order_ids by product category (worst first)
SELECT c.category, COUNT(*) AS duplicated_orders
FROM cleaned c
JOIN (SELECT order_id FROM valid GROUP BY order_id HAVING COUNT(*) > 1) d
  ON c.order_id = d.order_id
GROUP BY c.category
ORDER BY duplicated_orders DESC;
