-- Day 15 — Pivot Tables: electronics retail chain (SQL / SQLite).
-- Dataset: data/sales.csv — 1,230 orders from 4 regions (West, North,
-- South, East) across Jan-Nov 2026. SQLite has no PIVOT keyword, so a
-- pivot is built with conditional aggregation: SUM(CASE WHEN ... THEN
-- ... END) turns one column's values into many columns. Same 6 business
-- questions as python_analysis.py — answers must match the pandas run.
-- revenue = qty * unit_price and H1 is Jan-Jun, H2 is Jul-Nov.
--
-- Cleaning (identical to the Python script), done once in the
-- `cleaned` view:
--   1. drop rows with a missing unit_price,
--   2. drop rows with qty <= 0 or unit_price <= 0,
--   3. drop duplicate order_id values (keep the first row loaded).
-- Rows with a missing city are KEPT — the region is still known, so
-- they still count in the region pivots.

CREATE VIEW cleaned AS
SELECT order_id, date, region, city, category, product, qty,
       unit_price, qty * unit_price AS revenue
FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY order_id
                                 ORDER BY rowid) AS rn
    FROM sales
    WHERE unit_price IS NOT NULL AND qty > 0 AND unit_price > 0
)
WHERE rn = 1;

-- Q1: Revenue pivot: region x category (Rs.)
SELECT * FROM (
SELECT region,
       SUM(CASE WHEN category = 'Mobile' THEN revenue ELSE 0 END)
           AS Mobile,
       SUM(CASE WHEN category = 'Laptop' THEN revenue ELSE 0 END)
           AS Laptop,
       SUM(CASE WHEN category = 'Accessories' THEN revenue ELSE 0 END)
           AS Accessories,
       SUM(CASE WHEN category = 'Home Appliances' THEN revenue ELSE 0 END)
           AS Home_Appliances,
       SUM(revenue) AS Total
FROM cleaned
GROUP BY region
UNION ALL
SELECT 'Total',
       SUM(CASE WHEN category = 'Mobile' THEN revenue ELSE 0 END),
       SUM(CASE WHEN category = 'Laptop' THEN revenue ELSE 0 END),
       SUM(CASE WHEN category = 'Accessories' THEN revenue ELSE 0 END),
       SUM(CASE WHEN category = 'Home Appliances' THEN revenue ELSE 0 END),
       SUM(revenue)
FROM cleaned
) ORDER BY CASE region
    WHEN 'West' THEN 1 WHEN 'North' THEN 2 WHEN 'South' THEN 3
    WHEN 'East' THEN 4 ELSE 5 END;

-- Q2: Units sold pivot: region x category
SELECT * FROM (
SELECT region,
       SUM(CASE WHEN category = 'Mobile' THEN qty ELSE 0 END) AS Mobile,
       SUM(CASE WHEN category = 'Laptop' THEN qty ELSE 0 END) AS Laptop,
       SUM(CASE WHEN category = 'Accessories' THEN qty ELSE 0 END)
           AS Accessories,
       SUM(CASE WHEN category = 'Home Appliances' THEN qty ELSE 0 END)
           AS Home_Appliances,
       SUM(qty) AS Total
FROM cleaned
GROUP BY region
UNION ALL
SELECT 'Total',
       SUM(CASE WHEN category = 'Mobile' THEN qty ELSE 0 END),
       SUM(CASE WHEN category = 'Laptop' THEN qty ELSE 0 END),
       SUM(CASE WHEN category = 'Accessories' THEN qty ELSE 0 END),
       SUM(CASE WHEN category = 'Home Appliances' THEN qty ELSE 0 END),
       SUM(qty)
FROM cleaned
) ORDER BY CASE region
    WHEN 'West' THEN 1 WHEN 'North' THEN 2 WHEN 'South' THEN 3
    WHEN 'East' THEN 4 ELSE 5 END;

-- Q3: Average order value pivot: region x category (Rs.)
-- Averages are rounded half-up from the exact integer sum / count:
-- CAST((sum * 100.0 / count + 0.5) AS INTEGER) / 100.0. Plain
-- ROUND() on the float mean rounds the other way for an exact .xx5
-- value (North Accessories is exactly Rs. 8,895.525: ROUND gives
-- 8,895.52, half-up gives 8,895.53) — the Python side uses Decimal
-- on the same integer sum / count, so both agree.
SELECT region,
       CAST((SUM(CASE WHEN category = 'Mobile' THEN revenue ELSE 0 END)
             * 100.0
             / COUNT(CASE WHEN category = 'Mobile' THEN 1 END) + 0.5)
            AS INTEGER) / 100.0 AS Mobile,
       CAST((SUM(CASE WHEN category = 'Laptop' THEN revenue ELSE 0 END)
             * 100.0
             / COUNT(CASE WHEN category = 'Laptop' THEN 1 END) + 0.5)
            AS INTEGER) / 100.0 AS Laptop,
       CAST((SUM(CASE WHEN category = 'Accessories' THEN revenue ELSE 0 END)
             * 100.0
             / COUNT(CASE WHEN category = 'Accessories' THEN 1 END) + 0.5)
            AS INTEGER) / 100.0 AS Accessories,
       CAST((SUM(CASE WHEN category = 'Home Appliances'
                      THEN revenue ELSE 0 END)
             * 100.0
             / COUNT(CASE WHEN category = 'Home Appliances' THEN 1 END)
             + 0.5) AS INTEGER) / 100.0 AS Home_Appliances
FROM cleaned
GROUP BY region
ORDER BY CASE region
    WHEN 'West' THEN 1 WHEN 'North' THEN 2 WHEN 'South' THEN 3
    ELSE 4 END;

-- Q4: Best month for each category (by revenue)
WITH monthly AS (
    SELECT category, strftime('%Y-%m', date) AS month,
           SUM(revenue) AS revenue
    FROM cleaned
    GROUP BY category, month
),
ranked AS (
    SELECT category, month, revenue,
           ROW_NUMBER() OVER (PARTITION BY category
                              ORDER BY revenue DESC, month ASC) AS rn
    FROM monthly
)
SELECT category, month, revenue
FROM ranked
WHERE rn = 1
ORDER BY category ASC;

-- Q5: Top category's share of each region's revenue (%) 
WITH reg_cat AS (
    SELECT region, category, SUM(revenue) AS revenue
    FROM cleaned
    GROUP BY region, category
),
reg_total AS (
    SELECT region, SUM(revenue) AS total
    FROM reg_cat
    GROUP BY region
),
share AS (
    SELECT rc.region, rc.category, rc.revenue, rt.total,
           CAST((rc.revenue * 10000.0 / rt.total + 0.5) AS INTEGER)
               / 100.0 AS share_pct,
           ROW_NUMBER() OVER (PARTITION BY rc.region
                              ORDER BY rc.revenue DESC) AS rn
    FROM reg_cat rc
    JOIN reg_total rt ON rt.region = rc.region
)
SELECT region, category, revenue, total, share_pct
FROM share
WHERE rn = 1
ORDER BY CASE region
    WHEN 'West' THEN 1 WHEN 'North' THEN 2 WHEN 'South' THEN 3
    ELSE 4 END;

-- Q6: Revenue growth H1 (Jan-Jun) -> H2 (Jul-Nov) per category (%)
-- Half-up rounding on the exact integer values, sign-aware so a
-- negative growth rounds away from zero the same way Decimal does.
WITH halves AS (
    SELECT category,
           SUM(CASE WHEN CAST(strftime('%m', date) AS INTEGER) <= 6
                    THEN revenue ELSE 0 END) AS h1_revenue,
           SUM(CASE WHEN CAST(strftime('%m', date) AS INTEGER) >= 7
                    THEN revenue ELSE 0 END) AS h2_revenue
    FROM cleaned
    GROUP BY category
),
growth AS (
    SELECT category, h1_revenue, h2_revenue,
           (h2_revenue - h1_revenue) * 10000.0 / h1_revenue
               AS growth_raw
    FROM halves
)
SELECT category, h1_revenue, h2_revenue,
       CAST(CASE WHEN growth_raw >= 0 THEN growth_raw + 0.5
                 ELSE growth_raw - 0.5 END AS INTEGER) / 100.0
           AS growth_pct
FROM growth
ORDER BY category ASC;
