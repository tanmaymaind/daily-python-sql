# Daily Python & SQL for Data Analysis

I'm teaching myself data analysis by doing one small, real exercise every
day. Each day I answer the same business questions twice — once in Python
(pandas) and once in SQL (SQLite) — on the same dataset, so both skills
grow together instead of one racing ahead of the other.

## How it works

- Every day lives in its own `day-NN-name/` folder.
- Each day has: a small dataset (`data/`), a Python analysis
  (`python_analysis.py`), the same analysis in SQL (`queries.sql` +
  `sql_analysis.py`), and a short write-up (`README.md`) with the real
  results I actually got.
- I run everything with free, local tools: Python 3, pandas, and SQLite
  (which comes built into Python). No paid services, no API keys.

## My rules for the series

- Real runnable code only — I run every script before I push it, and the
  write-up carries the numbers it actually printed.
- One day = one small exercise. Small and daily beats big and rare.
- Never backdate commits.

## Progress

| Day | Exercise | Skills |
|-----|----------|--------|
| 01 | [Sales Analysis: Revenue by Region & Product](day-01-sales-analysis/) ✅ | pandas groupby, SQL GROUP BY / ORDER BY / LIMIT |
| 02 | [Customer & Orders: JOINs](day-02-customer-orders-joins/) ✅ | pandas merge, SQL JOIN / LEFT JOIN / HAVING / subquery |
| 03 | [Salesperson Performance: Window Functions](day-03-salesperson-window-functions/) ✅ | pandas rank/cumsum/shift, SQL RANK / ROW_NUMBER / LAG / window SUM & AVG |
| 04 | [Monthly Sales Trend: Date Functions](day-04-monthly-sales-trend/) ✅ | pandas dt.strftime/dt.quarter/dt.dayofweek, SQL strftime / LAG / CASE |
| 05 | [Product Profitability: CASE WHEN & CTEs](day-05-product-profitability-case-when/) ✅ | pandas np.select / groupby.transform / nlargest, SQL CASE WHEN / CTEs / JOIN |
| 06 | [Data Cleaning: Nulls, Duplicates & Types](day-06-data-cleaning-customers/) ✅ | pandas duplicated / str.strip / str.title / isdigit, SQL DISTINCT / ROW_NUMBER / TRIM / GLOB |
| 07 | [Employee Hierarchy: Self-Joins](day-07-employee-hierarchy-self-joins/) ✅ | pandas self-merge / recursive climb, SQL self-JOIN / WITH RECURSIVE CTE |
| 08 | [HAVING vs WHERE: Food-Delivery Orders](day-08-having-vs-where/) ✅ | pandas groupby filter / .query, SQL WHERE vs HAVING / CTE |
| 09 | [String Functions: Bookstore Catalogue](day-09-string-functions-bookstore/) ✅ | pandas str.contains / str.len / str.split / str.upper, SQL LIKE / LENGTH / SUBSTR / INSTR / UPPER / \|\| |
| 10 | [CTEs in Detail: Monthly Profitability](day-10-ctes-monthly-profitability/) ✅ | CTE chains (cleaned → monthly → ranked), SQL RANK / LAG, pandas rank / shift |
| 11 | [Subqueries: Classic Interview Questions](day-11-subqueries-employees/) ✅ | Scalar & correlated subqueries, MAX-in-MAX, HAVING subquery, NOT EXISTS |
| 12 | [UNION and Duplicates: Two City Sales Files](day-12-union-duplicates-city-sales/) ✅ | UNION vs UNION ALL, dedupe on order_id, ROW_NUMBER / PARTITION BY |
| 13 | [EDA: Exploring 5,000 Sales Orders](day-13-eda-sales-exploration/) ✅ | describe / missing values / outliers (mean + 3σ), correlation, SQLite median & std tricks |
| 14 | [Data Visualisation: One Bar, One Line, One Scatter, One Histogram](day-14-data-visualisation/) ✅ | bar / line / scatter / histogram, when to use which chart, matplotlib SVG, paise-exact median |
| 15 | [Pivot Tables: Region × Category](day-15-pivot-tables/) ✅ | pandas pivot_table, SQL conditional aggregation, margins / UNION ALL totals, half-up rounding from exact integers |
| 16 | [Cohort Thinking: Do Customers Come Back?](day-16-cohort-thinking/) ✅ | first-order cohorts, ROW_NUMBER per customer, SQLite median trick, repeat rate by cohort & first category |
| 17 | [Funnel Analysis: Signup → First Order → Second Order](day-17-funnel-analysis/) ✅ | funnel step counts, drop-off %, conversion by channel & month, median days to first order |
| 18 | [RFM Analysis: Who Are My Best Customers, and Who Is Drifting Away?](day-18-rfm-analysis/) ✅ | RFM scoring, NTILE quintiles, segment rules, revenue at risk |
| 19 | [Rolling Average: Is My Shop Actually Growing, or Is It Just a Good Week?](day-19-rolling-average/) ✅ | 7-day rolling average, window functions, complete calendar vs skipped zero days |
| 20 | [Percentile and Top-N per Group: Which Products Carry Each Category, and Where Do Salaries Really Sit?](day-20-percentile-top-n-per-group/) ✅ | Top 3 products carry 49.84% of revenue; P90 salary Rs. 1,02,600, top 10% earners take 20.57% of the salary bill |
| 21 | [Date Series: Which Days Had No Sales at All?](day-21-date-series/) ✅ | 19 of 90 days had zero sales (21.11%); the naive daily average overstates revenue by 26.76% — build the calendar first |
| 22 | [Text Cleaning (advanced): How Dirty Is My Customer List, Really?](day-22-text-cleaning/) ✅ | 77.40% of rows had a problem; cleaning took fully-clean rows from 23.30% to 78.20% and found 60 duplicate customers in 2,000 rows |
| 23 | [4-table JOIN: How Much Money Did We Actually Collect?](day-23-four-table-joins/) ✅ | Billed Rs. 62,55,058.40, collected 94.37%; Rs. 3,52,439.16 stuck in unpaid, half-paid and failed orders across 4 joined tables |
| 24 | [Churn: Who Has Gone Quiet, and What Were They Worth?](day-24-churn-analysis/) ✅ | 332 of 710 ordering customers silent 90+ days (46.76%); Rs. 15,62,542.23 past revenue at risk (39.82%), Aurangabad leaking fastest at 55.93% |
| 25 | [A/B Test Basics: Is the New Checkout Really Better?](day-25-ab-test-basics/) ✅ | B converts 14.82% vs A 12.83% (+15.55% lift) but p = 0.0676 — promising, not proven; two-proportion z-test by hand, 95% CI, COALESCE NULL trap |
| 26 | [Outlier Detection: Which Orders Are Lying to Us?](day-26-outlier-detection/) ✅ | 342 IQR outliers hold 63.19% of revenue but 327 are genuine; 30 mismatched orders overstate revenue by 22.03% — hand-built quartiles in SQL, TEMP TABLE speed fix |
| 27 | [SQL Report: One Monthly Table for My Manager](day-27-sql-monthly-report/) ✅ | One-query monthly report (CTE + LAG MoM + running SUM + share of year); Oct net Rs. 50,16,153.72 is 2.46x June, returns eat 6.10% of gross, Electronics is 66.04% of net |
| 28 | [Python Automation: One Script Cleans, Summarises and Saves](day-28-python-automation/) ✅ | One run cleans 1,825 messy rows and saves summary_report.csv; raw file overstates revenue by Rs. 24,248, Smart Watch alone is 23.16% of revenue |
| 29 | [Build Your Own Dataset: A Tiffin Service I Designed Myself](day-29-build-your-own-dataset/) ✅ | Designed weights (weekday lunch, veg 62%, UPI 68%) came back close but not exact; June orders highest yet revenue fell 5.27% - average order value matters |
| 30 | [Summary Project: One Year of My Store, Full Flow](day-30-summary-project/) ✅ | 6,031 orders cleaned to 5,976; Electronics 71.96% of Rs. 1.72 crore revenue, Smartphone alone 46.45%, Nov 2.52x June, Beauty returns 13.37% - cleaning + Python + SQL view + 4 charts, series complete |
