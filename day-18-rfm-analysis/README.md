# Day 18 — RFM Analysis: Who Are My Best Customers, and Who Is Drifting Away?

An Indian online store has 850 customers who ordered through 2026 —
but not all customers are equal. Some order every month, some ordered
once in January and never came back. RFM scoring sorts them out: how
**recently** someone ordered (Recency), how **often** (Frequency), and
how **much** they spent (Monetary). Each customer gets a 1–5 score on
each letter, and the three scores together put them in a segment the
store can actually act on — reward the best, win back the at-risk.

## Dataset

`data/orders.csv` — 1,583 rows, 5 columns (`order_id`,
`customer_id`, `order_date`, `amount`, `city`). Orders of an Indian
online store, Jan–Nov 2026, 850 customers and 10 cities. Synthetic
practice data (generated with Python, seed 18) — no real store's
data, so it is labelled honestly as synthetic.

The file is slightly dirty on purpose: 30 duplicate `order_id`
rows, 20 rows with a missing order date, 15 rows with a missing
amount, 10 rows with a negative amount, and 5 rows with amount 0.
Both scripts clean it the same way — drop missing dates, drop
missing amounts, drop amounts of 0 or less, dedupe on `order_id` —
and after cleaning there are **1,503 orders from 850 customers**.
Reference date ("today") is 2026-11-30, the last day in the data.

One thing about the data: November was the last month in the file,
so a customer whose last order was in early 2026 looks "lost" even
if they simply shop once a year. Recency is measured against the
file's end date, not against a real "today" — that is the honest
way to read it.

## Questions & results

| # | Question | Answer |
|---|----------|--------|
| Q1 | RFM overview | **850 customers, Rs. 30,44,101 total revenue.** Average customer: last order **134.52 days ago**, **1.77 orders**, **Rs. 3,581.30** spent |
| Q2 | Who scores 5 on each letter? | **170 customers (20.0%)** score 5 on Recency, **170 (20.0%)** on Frequency, **170 (20.0%)** on Monetary — exactly one fifth each, because the scores are quintiles. **40 customers score a perfect 555** |
| Q3 | Customers and revenue by segment | **Best: 138 customers, Rs. 10,11,004 (33.21%)** · Loyal: 138, Rs. 6,07,467 (19.96%) · At risk: 151, Rs. 4,59,674 (15.10%) · Others: 145, Rs. 4,11,898 (13.53%) · Lost: 189, Rs. 3,64,296 (11.97%) · New: 89, Rs. 1,89,762 (6.23%) |
| Q4 | Best customers | **138 Best customers (16.24%) bring Rs. 10,11,004 — a third of all revenue (33.21%)**. Top customer: **C0659 — R5 F5 M5, Rs. 18,375, last order 31 days ago** |
| Q5 | Revenue at risk | **340 customers (40.0%) are At risk or Lost**, and their past spend is **Rs. 8,23,970 — 27.07% of all revenue** the store has already earned from people who may never come back |
| Q6 | One-time buyers | **466 customers (54.82%) ordered exactly once**, bringing **Rs. 9,18,980 (30.19% of revenue)** — more than half the customer base has never had a reason to return |

## What I found

- A small group carries the store: 138 Best customers (16.24%) bring a third of all revenue (Rs. 10,11,004 of Rs. 30,44,101), and they spend Rs. 7,326.12 each on average — nearly four times the Lost group's Rs. 1,927.49. Keeping these 138 happy matters more than finding 138 new signups.
- 40% of the customer base is slipping away: 340 customers are At risk or Lost, and they already spent Rs. 8,23,970 with the store (27.07% of revenue). The At-risk ones (151) ordered often but not recently — a reminder or a small offer could still bring them back; the Lost ones (189) probably need a bigger reason.
- More than half the customers ordered only once: 466 one-time buyers (54.82%) brought Rs. 9,18,980. The store is good at getting a first order and weak at getting a second — the fix is not more ads, it is a follow-up after the first delivery.

## Chart

![Revenue by RFM segment](chart.svg)

*Horizontal bar chart: revenue by RFM segment — Best Rs. 10,11,004 (33.21%), Loyal Rs. 6,07,467 (19.96%), At risk Rs. 4,59,674 (15.10%), Others Rs. 4,11,898 (13.53%), Lost Rs. 3,64,296 (11.97%), New Rs. 1,89,762 (6.23%). What matters: the two smallest groups by count (Best and Loyal) bring over half the revenue, while the biggest group (Lost, 189 customers) brings the least per person.*

## Python vs SQL approach

| Step | Python (pandas) | SQL (SQLite) |
|------|-----------------|--------------|
| Clean the orders | `dropna` on date/amount, `amount > 0`, `drop_duplicates("order_id")` | `WHERE order_date IS NOT NULL AND amount IS NOT NULL AND amount > 0` + `ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY rowid)` |
| RFM per customer | `groupby("customer_id")` — max date, count, sum | `GROUP BY customer_id` — `MAX(order_date)`, `COUNT(*)`, `SUM(CAST(amount AS INTEGER))` |
| Recency | `(2026-11-30 - last_order).dt.days` | `CAST(julianday('2026-11-30') - julianday(MAX(order_date)) AS INTEGER)` |
| Quintile scores | custom `ntile()` — first groups take the extra row, same as SQLite NTILE | `NTILE(5) OVER (ORDER BY ... ASC, customer_id ASC)`, R score = `6 - NTILE` |
| Segments | `segment()` function, rules checked in order | `CASE WHEN ...` with the same rules in the same order |
| Top 5 customers | `sort_values(["rfm_score", "monetary", "customer_id"])` | `ORDER BY rfm_score DESC, monetary DESC, customer_id ASC LIMIT 5` |
| Percentages | `Decimal` half-up from exact integers | `CAST((x * 10000.0 / n + 0.5) AS INTEGER) / 100.0` |

## How to run

```bash
python3 python_analysis.py   # pandas version (also saves chart.svg)
python3 sql_analysis.py      # loads the CSV into SQLite and runs queries.sql
```

Both print the same answers. The biggest lesson: **RFM is just three
numbers per customer** — days since the last order, how many orders,
how much money — and once those three are in a table, quintiles and
segments are a few lines of code in either language.

## What I learned

- Quintiles are trickier than they look: my first worry was that
  pandas and SQLite would split the fifths differently when 850
  does not divide evenly — but it does divide evenly (170 each), so
  both agreed on the first try. I still wrote the pandas `ntile()`
  to copy SQLite's rule (first groups take the extra row) so it
  stays correct on any customer count, not just this one.
- Averages can mislead: the average customer spent Rs. 3,581.30,
  but the average Best customer spent Rs. 7,326.12 and the average
  Lost customer only Rs. 1,927.49. One overall average hides three
  very different kinds of customer — that is exactly why RFM
  segments exist.
- My guess before running Q6 was that one-time buyers would be a
  small share of revenue — the numbers said the opposite: 30.19%
  of revenue comes from people who never came back. Checking a
  guess against the data instead of trusting it is the whole point
  of the exercise.

Tools: Python (pandas) + SQL (SQLite), answers matched.
