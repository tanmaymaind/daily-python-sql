# Day 27 — SQL Report: One Monthly Table for My Manager

My manager wants one clean monthly report for 2026 — orders,
customers, revenue, returns and growth for every month. Can I
build the whole table in one SQL query instead of stitching
numbers together by hand every month?

## Dataset

`data/orders.csv` — one year of orders of an Indian online store,
Jan–Dec 2026 (synthetic practice data, generated with Python,
seed 27):

| File | Rows | Columns |
|------|------|---------|
| `orders.csv` | 3,791 | `order_id`, `order_date`, `customer_id`, `city`, `category`, `status`, `quantity`, `unit_price`, `order_amount` |

The mess was put in on purpose: 20 exact duplicate rows, 15 rows
with a blank amount and 10 rows with a zero/negative amount. A
clean row is the first row per `order_id` with an amount above
zero — that leaves 3,746 orders. Of those, 163 are `Cancelled`
and never became sales, so the report counts the 3,583
`Delivered` + `Returned` orders. Gross revenue counts both,
net revenue counts Delivered only — that one definition is the
whole difference between the two columns.

The report itself is one query (in `queries.sql`): a CTE first
makes one row per month, then window functions add what a manager
asks next — `LAG` for month-on-month growth, a running `SUM` for
cumulative net, and `SUM() OVER ()` for each month's share of
the year. It is saved as a TEMP TABLE so the follow-up questions
reuse the same report instead of recomputing it.

## Questions & results

| # | Question | Answer |
|---|----------|--------|
| Q1 | The monthly report table | **12 rows, one per month: orders, customers, units, gross, returns, net, AOV, return %, MoM %, cumulative net, share of year. Year net = Rs. 3,78,69,587.53 on gross Rs. 4,03,28,857.47** |
| Q2 | Best and worst month? | **Best 2026-10 (Diwali season) net Rs. 50,16,153.72; worst 2026-06 net Rs. 20,37,944.48 — best is 2.46x the worst, gap Rs. 29,78,209.24** |
| Q3 | How did the year grow? | **Net grew in 6 of 11 months. Biggest rise 2026-10 (+51.95%), biggest fall 2026-06 (−38.94%). H1 net Rs. 1,67,38,758.53, H2 net Rs. 2,11,30,829.00 (+26.24% vs H1)** |
| Q4 | What do returns cost? | **259 returned orders (7.23% of orders) took back Rs. 24,59,269.94 — 6.10% of gross. Worst month 2026-01 (10.36% returned); worst category Fashion (13.88% of its orders)** |
| Q5 | Which category carries the year? | **Electronics net Rs. 2,50,09,907.37 — 66.04% of the year's net. In October it was 69.80% of the month (Rs. 35,01,060.26)** |
| Q6 | Basket size and customers? | **AOV Jan–Mar Rs. 12,508.90 vs Oct–Dec Rs. 11,170.16 (−10.70%), while monthly customers rose Jan 233 → Dec 304. Left out: 163 cancelled orders worth Rs. 20,07,162.96** |

October alone is 13.25% of the whole year's net revenue, and
June is only 5.38% — the same store, the same team, a 2.46x
difference. That is seasonality a manager can plan stock and
staffing around, and it falls straight out of the one table.

## What I found

- The year is really two businesses: a normal store doing
  Rs. 20–34 lakh net a month, and a Diwali store doing
  Rs. 50,16,153.72 in October (+51.95% in one month, 13.25% of
  the year). Stock, delivery capacity and support staff planned
  on the average month will break in October and sit idle in
  June (Rs. 20,37,944.48, −38.94%). Plan by this table, not by
  the yearly average.
- Returns quietly eat 6.10% of gross (Rs. 24,59,269.94), and
  they are not spread evenly: Fashion returns 13.88% of its
  orders, and January — right after the sale season — returned
  10.36%. June's crash is also partly returns: Rs. 3,32,437.09
  came back that month, the most of any month. Fixing Fashion
  sizing/photos and January sale quality would show up directly
  in the net column.
- Growth is coming from more customers, not bigger baskets.
  H2 net is 26.24% above H1 and monthly customers rose from
  233 to 304, but AOV fell 10.70% (Rs. 12,508.90 → Rs. 11,170.16).
  And 66.04% of net revenue is one category, Electronics — if
  that category has a bad quarter, the whole report has a bad
  quarter. The next lever is basket size and a second strong
  category, not just more traffic.

![Monthly net revenue 2026](chart.svg)

*Monthly net revenue 2026 (green bars, Rs. lakh) with returns
stacked on top in red: October towers over the year at
Rs. 50.2 lakh net, June is the clear dip, and the red slice
shows returns are a real cost every single month, not a
one-time problem.*

## What I learned

A manager-ready report is mostly definitions, not clever SQL:
gross vs net, whether cancelled orders count, AOV over delivered
orders only. Once those were fixed, one query did everything —
a CTE for the monthly rows, conditional `SUM(CASE WHEN ...)` for
returns vs net in the same pass, then `LAG` and running `SUM`
window functions for growth and cumulative totals. Two small
traps: the first month's MoM is NULL because `LAG` has no
previous row (pandas turned that into `nan` until I handled it),
and percentages only matched between Python and SQL after I
rounded half-up in Python the same way SQLite `ROUND` does.
Saving the report as a TEMP TABLE meant Q2–Q6 all read the same
table the manager sees — one definition, no drift.

**Tools:** Python (pandas) + SQL (SQLite), answers matched.
