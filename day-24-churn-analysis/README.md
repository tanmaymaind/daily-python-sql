# Day 24 — Churn: Who Has Gone Quiet, and What Were They Worth?

As of 30 Nov 2026, how many of my customers have not ordered in
more than 90 days, how much past revenue do they represent, and
where (city, channel) is the risk worst — so I know who to try to
win back first?

## Dataset

`data/` — customers and orders of an Indian online store
(synthetic practice data, generated with Python, seed 24):

| File | Rows | Columns |
|------|------|---------|
| `customers.csv` | 810 | `customer_id`, `name`, `city`, `acquisition_channel`, `signup_date` |
| `orders.csv` | 2,828 | `order_id`, `customer_id`, `order_date`, `order_amount` |

The mess was put in on purpose: 10 duplicate customer rows, 25 exact
duplicate orders, 15 orders with no customer, 12 orders for unknown
customer C9999, 10 orders with a zero / negative / blank amount and
8 orders dated after 30 Nov 2026. A clean order is the first row per
`order_id`, with a known customer, amount > 0 and date on or before
30 Nov 2026 — that leaves 800 unique customers and 2,758 clean
orders.

Status is counted from each customer's **last** clean order:
**Active** = 0–90 days ago, **At risk** = 91–180 days,
**Churned** = more than 180 days, plus **Never ordered**.

## Questions & results

| # | Question | Answer |
|---|----------|--------|
| Q1 | Overview | **800 unique customers, 2,758 clean orders; 710 ordered at least once, 90 never ordered; total revenue Rs. 39,23,565.46; median days since last order 84** |
| Q2 | Status breakdown | **Active 378 (47.25%), past revenue Rs. 23,61,023.23 (60.18%). At risk 219 (27.38%), Rs. 10,58,226.13 (26.97%). Churned 113 (14.13%), Rs. 5,04,316.10 (12.85%). Never ordered 90 (11.25%)** |
| Q3 | Revenue at risk | **332 customers (46.76% of those who ever ordered) are silent 90+ days; their past revenue is Rs. 15,62,542.23 (39.82% of all revenue); average past spend Rs. 4,706.45 vs Rs. 6,246.09 for active; only 53 of them (15.96%) ordered just once** |
| Q4 | Risk by city | **Aurangabad worst at 55.93% (33 of 59), then Thane 50.60%, Nashik 50.49%, Nagpur 48.39%, Mumbai 48.13%; Pune best at 37.84% (70 of 185). Mumbai holds the most past revenue at risk, Rs. 4,19,989.80** |
| Q5 | Risk by channel | **Organic worst at 50.20% (124 of 247), Google Ads 46.10%, Instagram Ads 45.16%, Referral best at 43.09% (53 of 123)** |
| Q6 | Top win-back targets | **Farah Singh (C0481, Nashik, churned, 202 days, Rs. 12,562.06); Rahul Patil (C0198, Nashik, at risk, 146 days, Rs. 11,885.59); Priya Nair (C0595, Aurangabad, churned, 214 days, Rs. 11,742.84)** |

## What I found

- Almost half the customer base has gone quiet: 332 of the 710
  customers who ever ordered (46.76%) have not ordered in 90+
  days, and they represent Rs. 15,62,542.23 — 39.82% of all past
  revenue. But they are not one-time trial buyers: only 15.96% of
  them ordered just once, so most were real repeat customers who
  drifted away. A win-back offer to the 219 "at risk" customers
  (91–180 days, Rs. 10,58,226.13 past revenue) is the cheapest
  revenue available — they already know the shop.
- Where a customer lives matters more than how they were found.
  Aurangabad is leaking fastest (55.93% silent) while Pune holds
  customers best (37.84%) — an 18-point gap. By channel the gap is
  smaller: Organic 50.20% vs Referral 43.09%. So before spending
  more on ads, check what is different in Aurangabad — delivery
  time, service, or a local competitor.
- The median customer last ordered 84 days ago — just inside the
  90-day line. That means a large group is about to cross into
  "at risk" in the next few weeks if nothing is done. A simple
  reminder at day 60–75, before the 90-day mark, would catch them
  while they still remember the shop. Also, 90 customers (11.25%)
  signed up and never ordered at all — a first-order offer is a
  separate, smaller problem than churn.

## Chart

![Past revenue by customer status](chart.svg)

*Bar chart: past revenue (Rs. lakh) for each customer status, with
customer counts. What matters: the At risk + Churned bars together
(Rs. 10.58 lakh + Rs. 5.04 lakh) are about two-thirds the size of
the Active bar — that is the revenue pool a win-back campaign is
playing for.*

## Python vs SQL approach

| Step | Python (pandas) | SQL (SQLite) |
|------|-----------------|--------------|
| Dedupe | `drop_duplicates("customer_id" / "order_id", keep="first")` | `ROW_NUMBER() OVER (PARTITION BY id ORDER BY rowid)`, keep `rn = 1` |
| Clean orders | boolean mask: known customer, amount > 0, date ≤ 30 Nov 2026 | same three conditions in `WHERE` |
| One row per customer | `groupby` orders, then `join` onto customers | `LEFT JOIN` + `GROUP BY` in the `customer_summary` view |
| Days since last order | `(AS_OF - last_order).dt.days` | `CAST(julianday('2026-11-30') - julianday(MAX(order_date)) AS INTEGER)` |
| Status | small `status()` function with if/elif | `CASE WHEN ... THEN 'Active' ... END` |
| Median days | `Series.median()` | `ROW_NUMBER()` over sorted days, average the middle row(s) |
| Money / percent | integer paise, half-up percent helper | `CAST(ROUND(amount * 100) AS INTEGER)`, same half-up formula in `printf` |

## What I learned

- Churn is just "days since the last order" plus a line you draw.
  The hard part is not the code, it is picking the line honestly:
  90 days here, and the median customer sits at 84 days, so the
  line choice changes the answer a lot. I should always report
  the median next to the churn number so the reader can judge.
- A LEFT JOIN is what keeps the 90 never-ordered customers in the
  answer. An INNER JOIN would have made churn look smaller than
  it is, because everyone who never bought would silently vanish.
- The dirty rows each needed a decision before any counting:
  duplicate orders would have inflated revenue, future-dated
  orders would have made churned customers look active, and
  zero/negative amounts would have dragged spend down. Cleaning
  rules written once, the same in both scripts, is why the
  answers matched to the paisa.

## Tools

Python (pandas) + SQL (SQLite), answers matched.
