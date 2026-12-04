# Day 16 — Cohort Thinking: Do Customers Come Back?

An Indian online grocery store gets new customers every month — but
do they ever come back? A customer's **cohort** is the month of their
first order. Grouping customers by cohort shows which months brought
sticky customers and which brought one-time buyers: `groupby` on the
first-order month in pandas, and `MIN(order_date)` plus
`ROW_NUMBER()` in SQLite.

## Dataset

`data/orders.csv` — 1,555 rows, 6 columns (`order_id`,
`customer_id`, `order_date`, `city`, `category`, `amount`). An
Indian online grocery store's orders, Jan–Nov 2026, 1,000 customers,
5 categories (Groceries, Fruits & Vegetables, Snacks & Beverages,
Personal Care, Home Essentials) and 10 cities. Synthetic practice
data (generated with Python, seed 16) — no real store's data, so it
is labelled honestly as synthetic.

The file is slightly dirty on purpose: 30 rows with a missing
`amount`, 15 rows with `amount <= 0`, 25 duplicate `order_id` rows,
and 20 rows with a missing city. Both scripts clean it the same way
— drop missing amounts, drop bad amounts, dedupe on `order_id` —
and the 20 rows with no city are kept, because the city is not
needed here. After cleaning: **1,485 orders from 979 customers**
(the file has 1,000 customer IDs, but 21 customers lost their only
order to a missing or wrong amount), **total revenue Rs. 14,95,902**.

One thing about the data: later orders stop at 2026-11-30, so the
newest cohorts had almost no time to repeat yet. That is a real
cohort effect, not a data error — and Q5 only compares mature
cohorts (Jan–Aug, 3+ months to repeat) for that reason.

## Questions & results

| # | Question | Answer |
|---|----------|--------|
| Q1 | How many customers came back? | **979 customers: 607 one-and-done, 372 came back (2+ orders) — repeat rate 38.0%**. 1,485 orders in total, avg 1.52 orders per customer |
| Q2 | Repeat rate by first-order month (cohort) | Mature cohorts repeat at **38.96–52.27%** (Mar best, Aug worst). Then it falls off a cliff: Sep 21.52%, Oct 14.10%, **Nov only 9.35%** — but those cohorts barely had time to repeat yet |
| Q3 | How fast do they come back? | Repeaters take a **median 60 days** from first to second order (fastest 7 days, slowest 136 days) — the second order is a slow decision, not an impulse |
| Q4 | Revenue: first orders vs repeat orders | First orders: Rs. 9,90,423; repeat orders: Rs. 5,05,479 — **repeat orders are 33.79% of revenue**. Two-thirds of the money still comes from people buying once |
| Q5 | Best and worst mature cohort (Jan–Aug) | **Best: Mar 2026 — 52.27%** (46 of 88 came back). **Worst: Aug 2026 — 38.96%** (30 of 77). Even the worst mature month beats every Sep–Nov cohort — but that gap is mostly time, not quality |
| Q6 | Repeat rate by first-order category | **Personal Care first buyers return most (40.30%)**, then Home Essentials (39.36%), Fruits & Vegetables (37.82%), Groceries (36.76%), Snacks & Beverages last (35.75%). The gap between best and worst is only 4.55 points — the first category is not the big lever |

## What I found

- The store runs on first orders: 607 of 979 customers never came back, and repeat orders are only 33.79% of revenue. Getting 5 more customers in every 100 to place a second order would add more revenue than finding 5 new customers — retention is the cheaper growth here, not acquisition.
- The newest cohorts look terrible (Nov: 9.35%) but that is mostly time, not quality — November customers had days to repeat, March customers had 8 months. Comparing cohorts of different ages as if they were equal quietly lies to you; always compare cohorts at the same age, or say plainly that the young ones are not mature yet.
- The second order takes a median 60 days, so the store has a long window to lose people in. A nudge around day 30–45 — a reminder, a small offer on the thing they bought first — lands before most repeaters would have come back on their own, and is a better bet than changing what they buy first: the best and worst first categories differ by only 4.55 points.

## Chart

![Repeat rate by cohort month](chart.svg)

*Bar chart: repeat rate (%) by first-order month, with cohort size (n) on each bar. What matters: the mature months (Jan–Aug) all sit between 39% and 52%, then the bars collapse for Sep–Nov — not because those customers are worse, but because they have barely had time to come back yet.*

## Python vs SQL approach

| Step | Python (pandas) | SQL (SQLite) |
|------|-----------------|--------------|
| First order per customer | `groupby("customer_id")["order_date"].transform("min")` | `MIN(order_date)` in a per-customer CTE |
| Order number per customer | `sort_values` (stable) + `groupby().cumcount() + 1` | `ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date, rowid)` |
| Cohort month | first date `.dt.strftime("%Y-%m")` | `strftime('%Y-%m', MIN(order_date))` |
| Came back? | `orders >= 2` boolean column | `CASE WHEN orders >= 2 THEN 1 ELSE 0 END` |
| Median days to 2nd order | `statistics.median` on the day gaps | `ROW_NUMBER()` over the gaps + `AVG` of the middle 1–2 rows |
| First vs repeat revenue | filter on the `rn` column | `SUM(CASE WHEN rn = 1 ...)` / `SUM(CASE WHEN rn > 1 ...)` |
| Best / worst cohort | `.idxmax()` / `.idxmin()` on the mature slice | `ROW_NUMBER()` ordered by repeat rate both ways in one CTE |
| Percentages | `Decimal` half-up from exact integers | `CAST((x * 10000.0 / n + 0.5) AS INTEGER) / 100.0` |

## How to run

```bash
python3 python_analysis.py   # pandas version (also saves chart.svg)
python3 sql_analysis.py      # loads the CSV into SQLite and runs queries.sql
```

Both print the same answers. The biggest lesson: **a cohort is just
a `GROUP BY` on the first date** — once every customer has a cohort
month and an order number, every question (did they return? how
fast? how much did repeats earn?) is a small aggregation on top.
And a cohort table only tells the truth when you compare cohorts at
the same age.

## What I learned

- Cohort thinking finally clicked for me: the first-order month is
  the customer's "batch", and grouping by it shows whether new
  customers are getting better or worse over time — a plain monthly
  revenue chart can never show that.
- The November cohort scared me at first — 9.35% repeat rate looked
  like a disaster — until I saw the data stops at 2026-11-30 and
  those customers had days, not months, to come back. Now I check
  cohort maturity before believing any repeat-rate number.
- SQLite has no MEDIAN, so I built it with `ROW_NUMBER()` and the
  average of the middle rows — and it matched Python's
  `statistics.median` exactly (60.0 days). The `(n+1)/2, (n+2)/2`
  trick handles odd and even counts in one line.

Tools: Python (pandas) + SQL (SQLite), answers matched.
