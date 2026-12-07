-- Day 20 — Percentile and Top-N per Group (SQL / SQLite).
-- Dataset: data/product_sales.csv — 1,258 sales rows of an Indian
-- electronics store, Jan–Nov 2026, 60 products, 6 categories,
-- 10 cities; data/employees.csv — 1,083 rows, 1,050 employees in
-- 8 departments. Same 6 business questions as python_analysis.py —
-- answers must match the pandas run.
--
-- Cleaning (identical to the Python script), done once in the
-- `cleaned_sales` and `cleaned_emp` views:
--   product_sales: drop rows with a missing sale_date, units or
--     unit_price; drop rows with units <= 0 or unit_price <= 0;
--     drop duplicate sale_id values (keep the first row loaded).
--     revenue = units * unit_price (whole rupees).
--   employees: drop rows with a missing department or salary; drop
--     rows with salary <= 0; drop duplicate employee_id values.
--
-- Percentiles use the nearest-rank method, the same integer formula
-- as Python: rank = (p * n + 99) / 100 (1-based), and the value is
-- the rank-th smallest value. SQLite has no PERCENTILE function, so
-- the ranking is built with ROW_NUMBER() and the rank is picked with
-- a CASE / subquery. Integer division in SQLite truncates, which is
-- exactly the (p*n + 99)//100 formula Python uses — no floating
-- point anywhere, so the two runs agree exactly.
--
-- Top-N per group is ROW_NUMBER() OVER (PARTITION BY category
-- ORDER BY revenue DESC, product_name ASC) — the product_name
-- tie-break keeps the ranking deterministic in both scripts.

CREATE VIEW cleaned_sales AS
SELECT sale_id, product_name, category, city, units, unit_price,
       sale_date,
       CAST(units AS INTEGER) * CAST(unit_price AS INTEGER) AS revenue
FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY sale_id
                                 ORDER BY rowid) AS rn
    FROM product_sales
    WHERE sale_date IS NOT NULL
      AND units IS NOT NULL
      AND unit_price IS NOT NULL
      AND units > 0
      AND unit_price > 0
)
WHERE rn = 1;

CREATE VIEW cleaned_emp AS
SELECT employee_id, name, department, city, salary, joining_date
FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY employee_id
                                 ORDER BY rowid) AS rn
    FROM employees
    WHERE department IS NOT NULL
      AND salary IS NOT NULL
      AND salary > 0
)
WHERE rn = 1;

CREATE VIEW prod_rev AS
SELECT category, product_name, SUM(revenue) AS revenue
FROM cleaned_sales
GROUP BY category, product_name;

CREATE VIEW prod_ranked AS
SELECT category, product_name, revenue,
       ROW_NUMBER() OVER (PARTITION BY category
                          ORDER BY revenue DESC, product_name ASC)
         AS rnk
FROM prod_rev;

-- Product revenues ranked ascending inside each category, with the
-- category's product count, so the P75 threshold is one row pick.
CREATE VIEW prod_asc AS
SELECT category, product_name, revenue,
       ROW_NUMBER() OVER (PARTITION BY category ORDER BY revenue)
         AS rn_asc,
       COUNT(*) OVER (PARTITION BY category) AS n_cat
FROM prod_rev;

CREATE VIEW prod_p75 AS
SELECT category, revenue AS p75
FROM prod_asc
WHERE rn_asc = (75 * n_cat + 99) / 100;

-- Salaries ranked ascending over all employees, with the total count.
CREATE VIEW emp_ranked AS
SELECT salary,
       ROW_NUMBER() OVER (ORDER BY salary) AS rn,
       COUNT(*) OVER () AS n
FROM cleaned_emp;

-- Salaries ranked ascending inside each department, with the
-- department's headcount, so P10 / P50 / P90 are one row pick each.
CREATE VIEW dept_ranked AS
SELECT department, salary,
       ROW_NUMBER() OVER (PARTITION BY department ORDER BY salary)
         AS rn,
       COUNT(*) OVER (PARTITION BY department) AS n
FROM cleaned_emp;

CREATE VIEW dept_pct AS
SELECT department,
       MAX(CASE WHEN rn = (10 * n + 99) / 100 THEN salary END) AS p10,
       MAX(CASE WHEN rn = (50 * n + 99) / 100 THEN salary END) AS p50,
       MAX(CASE WHEN rn = (90 * n + 99) / 100 THEN salary END) AS p90,
       COUNT(*) AS n_emp
FROM dept_ranked
GROUP BY department;

-- Q1: overview — clean sale rows, products, categories, total
-- revenue, clean employees, departments, total salary bill.
SELECT
  (SELECT COUNT(*) FROM cleaned_sales) AS n_sales,
  (SELECT COUNT(DISTINCT product_name) FROM prod_rev) AS n_products,
  (SELECT COUNT(DISTINCT category) FROM prod_rev) AS n_cats,
  (SELECT SUM(revenue) FROM cleaned_sales) AS total_rev,
  (SELECT COUNT(*) FROM cleaned_emp) AS n_emp,
  (SELECT COUNT(DISTINCT department) FROM cleaned_emp) AS n_depts,
  (SELECT SUM(CAST(salary AS INTEGER)) FROM cleaned_emp)
    AS total_salary;

-- Q2: top 3 products per category — how many, the best-selling
-- product overall, and the top 3's combined revenue and share.
SELECT
  (SELECT COUNT(*) FROM prod_ranked WHERE rnk <= 3) AS n_top3,
  (SELECT product_name FROM prod_rev
   ORDER BY revenue DESC, product_name ASC LIMIT 1) AS best_product,
  (SELECT category FROM prod_rev
   ORDER BY revenue DESC, product_name ASC LIMIT 1) AS best_category,
  (SELECT revenue FROM prod_rev
   ORDER BY revenue DESC, product_name ASC LIMIT 1) AS best_rev,
  (SELECT SUM(revenue) FROM prod_ranked WHERE rnk <= 3) AS top3_rev,
  ROUND(100.0 * (SELECT SUM(revenue) FROM prod_ranked
                 WHERE rnk <= 3) /
        (SELECT SUM(revenue) FROM cleaned_sales), 2) AS top3_share;

-- Q3: salary percentiles overall (nearest-rank) — P10, P25, P50,
-- P75, P90.
SELECT
  (SELECT salary FROM emp_ranked WHERE rn = (10 * n + 99) / 100)
    AS p10,
  (SELECT salary FROM emp_ranked WHERE rn = (25 * n + 99) / 100)
    AS p25,
  (SELECT salary FROM emp_ranked WHERE rn = (50 * n + 99) / 100)
    AS p50,
  (SELECT salary FROM emp_ranked WHERE rn = (75 * n + 99) / 100)
    AS p75,
  (SELECT salary FROM emp_ranked WHERE rn = (90 * n + 99) / 100)
    AS p90;

-- Q4: top 10% earners — employees earning at least the P90 salary:
-- how many, their combined salary, share of the salary bill, and
-- the department with the most of them.
SELECT
  (SELECT COUNT(*) FROM cleaned_emp
   WHERE CAST(salary AS INTEGER) >=
         (SELECT salary FROM emp_ranked
          WHERE rn = (90 * n + 99) / 100)) AS n_top,
  (SELECT salary FROM emp_ranked WHERE rn = (90 * n + 99) / 100)
    AS p90,
  (SELECT SUM(CAST(salary AS INTEGER)) FROM cleaned_emp
   WHERE CAST(salary AS INTEGER) >=
         (SELECT salary FROM emp_ranked
          WHERE rn = (90 * n + 99) / 100)) AS top_sal,
  ROUND(100.0 * (SELECT SUM(CAST(salary AS INTEGER)) FROM cleaned_emp
                 WHERE CAST(salary AS INTEGER) >=
                       (SELECT salary FROM emp_ranked
                        WHERE rn = (90 * n + 99) / 100)) /
        (SELECT SUM(CAST(salary AS INTEGER)) FROM cleaned_emp), 2)
    AS top_share,
  (SELECT department FROM cleaned_emp
   WHERE CAST(salary AS INTEGER) >=
         (SELECT salary FROM emp_ranked
          WHERE rn = (90 * n + 99) / 100)
   GROUP BY department
   ORDER BY COUNT(*) DESC, department ASC LIMIT 1) AS top_dept,
  (SELECT COUNT(*) FROM cleaned_emp
   WHERE CAST(salary AS INTEGER) >=
         (SELECT salary FROM emp_ranked
          WHERE rn = (90 * n + 99) / 100)
     AND department = (SELECT department FROM cleaned_emp
                       WHERE CAST(salary AS INTEGER) >=
                             (SELECT salary FROM emp_ranked
                              WHERE rn = (90 * n + 99) / 100)
                       GROUP BY department
                       ORDER BY COUNT(*) DESC, department ASC LIMIT 1))
    AS top_dept_n;

-- Q5: products above their category's 75th percentile — how many,
-- their combined revenue and share of all revenue.
SELECT
  (SELECT COUNT(*) FROM prod_rev p
   JOIN prod_p75 t ON t.category = p.category
   WHERE p.revenue > t.p75) AS n_above,
  (SELECT COUNT(*) FROM prod_rev) AS n_products,
  (SELECT SUM(p.revenue) FROM prod_rev p
   JOIN prod_p75 t ON t.category = p.category
   WHERE p.revenue > t.p75) AS above_rev,
  ROUND(100.0 * (SELECT SUM(p.revenue) FROM prod_rev p
                 JOIN prod_p75 t ON t.category = p.category
                 WHERE p.revenue > t.p75) /
        (SELECT SUM(revenue) FROM cleaned_sales), 2) AS above_share;

-- Q6: salary percentiles by department — highest and lowest median
-- salary, and the widest pay gap (P90 minus P10).
SELECT
  (SELECT department FROM dept_pct
   ORDER BY p50 DESC, department ASC LIMIT 1) AS hi_med_dept,
  (SELECT MAX(p50) FROM dept_pct) AS hi_med,
  (SELECT department FROM dept_pct
   ORDER BY p50 ASC, department ASC LIMIT 1) AS lo_med_dept,
  (SELECT MIN(p50) FROM dept_pct) AS lo_med,
  (SELECT department FROM dept_pct
   ORDER BY (p90 - p10) DESC, department ASC LIMIT 1) AS wide_dept,
  (SELECT MAX(p90 - p10) FROM dept_pct) AS wide_gap;

-- TABLE: the full top-3-per-category table, same order and values as
-- the pandas script prints, so the two runs can be diffed.
SELECT category, product_name, revenue
FROM prod_ranked
WHERE rnk <= 3
ORDER BY category, rnk;
