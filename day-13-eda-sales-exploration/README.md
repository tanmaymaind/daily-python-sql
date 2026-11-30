# Day 13 — EDA: Exploring 5,000 Sales Orders Before Analysing Them

We have 5,040 rows of sales data from an Indian retail store
(Jan–Oct 2026) and we have never really looked at it — what is
actually in this data, what is dirty, what is normal, and what stands
out as unusual? Today is EDA: describe the data first, check missing
values and duplicates, find the outliers, and check what moves
together — before trusting any total or average.

## Dataset

`data/sales.csv` — 5,040 rows, 11 columns (`order_id`,
`order_date`, `customer_id`, `product`, `category`, `city`,
`quantity`, `unit_price`, `discount_pct`, `amount`,
`payment_method`). An Indian retail store's orders, Jan–Oct 2026, 5
categories (Electronics, Grocery, Clothing, Home & Kitchen, Beauty)
and 8 cities. Synthetic practice data (generated with Python, seed
42) — no real store's data, so it is labelled honestly as synthetic.

The file is slightly dirty on purpose: 61 rows with a missing amount,
46 with a missing city, 36 with a missing payment method, 46 rows
with amount <= 0, 20 rows with quantity <= 0, and 40 duplicate
`order_id` rows. Both scripts clean it the same way — drop missing
amounts, drop amount/quantity <= 0, dedupe on `order_id` — and 45
clean orders still have no city recorded (kept, they just cannot be
grouped by city). After cleaning: **4,895 orders**.

## Questions & results

| # | Question | Answer |
|---|----------|--------|
| Q1 | What is in the file — shape, missing values, duplicates? | **5,040 rows x 11 columns**, Jan 2026–Oct 2026. Missing: amount 61 (1.21%), city 46 (0.91%), payment method 36 (0.71%). **40 duplicate `order_id` rows**. `describe()` already warns me: amount ranges from Rs. -35,391.45 to Rs. 16,91,523, mean Rs. 14,931.23 but median only Rs. 2,535.30 |
| Q2 | Clean totals — orders, revenue, average vs median order | **4,895 clean orders, total revenue Rs. 7,41,81,741.45, average order Rs. 15,154.59, median order Rs. 2,572.00** — the mean is 5.89x the median, so the average is pulled up by a few very big orders |
| Q3 | Revenue by category | **Electronics Rs. 6,47,08,213.05 (87.23%)** from 1,416 orders; Home & Kitchen Rs. 40,50,320.10 (5.46%); Clothing Rs. 38,19,992.90 (5.15%); Beauty Rs. 8,27,715.75 (1.12%); Grocery Rs. 7,75,499.65 (1.05%) from 1,178 orders |
| Q4 | Revenue by city | **Mumbai Rs. 1,43,31,153.25 (19.32%)**, Delhi Rs. 1,29,62,001.85 (17.47%), Bengaluru Rs. 1,01,20,809.70 (13.64%), Pune Rs. 91,68,775.00 (12.36%), Chennai Rs. 84,63,941.85 (11.41%), Hyderabad Rs. 72,09,816.20 (9.72%), Kolkata Rs. 66,62,082.45 (8.98%), Jaipur Rs. 44,02,609.75 (5.93%). 45 clean orders have no city |
| Q5 | Monthly revenue — best and worst month | **Best: May 2026, Rs. 98,07,800.05** (518 orders). **Worst: April 2026, Rs. 62,15,356.85** (485 orders). The other months sit between Rs. 65 lakh and Rs. 86 lakh |
| Q6 | Outliers and correlation — what is unusual, what moves together? | Outlier line (mean + 3 x std) is Rs. 1,57,403.12. **58 orders (1.18%) sit above it, but they carry Rs. 1,68,50,879.50 — 22.72% of all revenue**. Largest single order: Rs. 16,91,523. Correlation quantity vs amount is **0.4319** (moderate); unit price vs quantity is **0.0068** (basically zero) |

## What I found

- The average order value is a lie if you read it alone: Rs. 15,154.59 sounds like a typical order, but the typical (median) order is only Rs. 2,572. Just 58 orders — 1.18% of all orders — carry 22.72% of the revenue, including one order of Rs. 16,91,523. Anyone planning stock or discounts on the average would be planning for a customer who barely exists — so report the median next to the mean, and look at the big orders separately.
- This is basically an electronics store: Electronics brings 87.23% of the revenue from only 28.9% of the orders, while Grocery brings 1,178 orders (24.1%) but only 1.05% of the revenue. Grocery brings the footfall, Electronics brings the money — so a "grow Grocery revenue" plan needs a different idea than "get more Grocery orders", because the orders are already there.
- Big orders are big because the item is expensive, not because customers buy many units: quantity vs amount correlates only 0.43, and unit price vs quantity is 0.0068 — there is no link at all between how expensive an item is and how many of it someone buys. And May (Rs. 98.08 lakh) beat April (Rs. 62.15 lakh) by 58% with only 33 more orders, so May had bigger baskets, not just more shoppers — worth checking what sale or festival ran in May before ordering stock the same way next year.

## Python vs SQL approach

| Step | Python (pandas) | SQL (SQLite) |
|------|-----------------|--------------|
| Shape & missing values | `df.shape`, `df[col].isna().sum()` | `COUNT(*)`, `COUNT(*) - COUNT(col)` per column |
| describe() | `df.describe()` on the numeric columns | `MIN / MAX / AVG` per column (full describe is a pandas job) |
| Cleaning | `dropna` on `amount`, filter `amount > 0` and `quantity > 0`, `drop_duplicates("order_id")` | `valid` view with the same `WHERE`, `cleaned` view with `ROW_NUMBER() OVER (PARTITION BY order_id)` keeping `rn = 1` |
| Q2 totals & median | `sum()`, `mean()`, `median()` | `SUM / AVG`, median via `ROW_NUMBER() OVER (ORDER BY amount)` picking the middle row(s) — SQLite has no MEDIAN function |
| Q3/Q4 groups | `groupby("category" / "city")["amount"].sum()` | `GROUP BY category / city` with `SUM(amount)`, city query adds `WHERE city IS NOT NULL` |
| Q5 monthly | `pd.to_datetime(...).dt.strftime("%Y-%m")` + groupby | `strftime('%Y-%m', order_date)` + `GROUP BY` |
| Q6 outliers | mean + 3 x `std(ddof=0)` (population std) | `AVG(amount)`, `SQRT(AVG(amount*amount) - AVG(amount)*AVG(amount))` — the same population std, so the threshold matches exactly |
| Q6 correlation | `df["quantity"].corr(df["amount"])` | Pearson formula from `SUM / COUNT` aggregates, rounded to 4 decimals |

## Chart

![Order amounts are right-skewed](chart.svg)

Order amounts are right-skewed — most orders are small, a few are
huge. The dashed orange line is the median (Rs. 2,572.00), the red
line is the mean (Rs. 15,154.59), and the green dotted line is the
outlier line (Rs. 1,57,403.12). 31 orders above Rs. 2,00,000 sit
beyond the chart's right edge — that long tail is where 22.72% of
the revenue hides.

## What I learned

- **Run `describe()` before any grouping.** The mean/median gap and
  the Rs. 16,91,523 maximum told me the data was skewed before I
  calculated a single total — if I had started with "revenue by
  category", I would never have known the average was misleading.
- **My SQL runner had two small bugs, and both were about comments.**
  First, a statement that started with a comment line got skipped
  entirely, so the `valid` view never existed; then a semicolon
  inside a comment (`clean; rows with no city...`) split one query
  into two broken pieces. I fixed the runner to strip comment lines
  before splitting on `;`, and I will not put `;` in SQL comments
  again.
- **SQLite has no MEDIAN and no percentile function**, so the median
  needed a `ROW_NUMBER() OVER (ORDER BY amount)` trick, and the
  population standard deviation needed the
  `SQRT(AVG(x*x) - AVG(x)*AVG(x))` formula. Both matched pandas
  exactly — including the two correlations to 4 decimal places
  (0.4319 and 0.0068).

## How to run

```bash
python3 python_analysis.py   # pandas version (also saves chart.svg)
python3 sql_analysis.py      # loads the CSV into SQLite and runs queries.sql
```

Both print the same answers. The biggest lesson: **look at the data
first — the shape of it changes what every number after it means.**
