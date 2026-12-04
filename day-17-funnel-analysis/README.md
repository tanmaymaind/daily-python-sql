# Day 17 — Funnel Analysis: Signup → First Order → Second Order

An Indian online grocery app signs up new users every month — but
how many actually place a first order, and how many come back for a
second one? Walking users down the funnel step by step shows where
they drop off: a `groupby` on each step in pandas, and `CASE WHEN`
counts in SQLite.

## Dataset

`data/users.csv` — 3,040 rows, 7 columns (`user_id`,
`signup_date`, `first_order_date`, `second_order_date`, `city`,
`signup_channel`, `first_order_amount`). Signups of an Indian
online grocery app, Jan–Nov 2026, 3,000 users, 5 signup channels
(Google Ads, Instagram, Organic, Referral, WhatsApp) and 10 cities.
Synthetic practice data (generated with Python, seed 17) — no real
app's data, so it is labelled honestly as synthetic.

The file is slightly dirty on purpose: 40 duplicate `user_id`
rows, 25 first orders dated before signup, 20 second orders with
no first order, 15 rows with a missing signup date, and 60 rows
with a missing signup channel. Both scripts clean it the same way
— drop missing signup dates, drop first-before-signup rows, drop
second-without-first rows, dedupe on `user_id` — and the 60 rows
with no channel are kept as "Unknown". After cleaning: **2,941
users** (not 2,940 — one duplicate turned out to be a clean copy of
a row that was dirtied afterwards, so it survived the cleaning;
see What I learned).

One thing about the data: orders stop at 2026-11-30, so November
signups had the least time to reach the second order. The funnel's
last step is slightly censored for the newest signups — a real
funnel effect, not a data error.

## Questions & results

| # | Question | Answer |
|---|----------|--------|
| Q1 | Users at each funnel step | **2,941 signups → 1,608 first orders (54.68%) → 654 second orders (22.24% of signups, 40.67% of first-order users)** |
| Q2 | Where do users drop off? | Signup → first order loses **1,333 users (45.32%)**; first order → second order loses **954 users (59.33%)** — the second step is the bigger leak |
| Q3 | Conversion by signup channel | **Referral converts best: 71.88%** place a first order, then Organic 58.26%, WhatsApp 57.93%, Unknown 56.67%, Google Ads 47.68%, Instagram last at 47.05%. For the second order, **WhatsApp leads at 46.27%** of first-order users |
| Q4 | How fast is the first order? | First-order users take a **median 3 days** from signup to first order (fastest 0 days — same day, slowest 52 days) — people decide quickly or not at all |
| Q5 | First-order conversion by signup month | **Best: Sep 2026 — 60.00%** (153 of 255). **Worst: Nov 2026 — 50.18%** (136 of 271). All other months sit between 51.84% and 57.25% |
| Q6 | First-order amount: repeaters vs one-time buyers | **Repeaters averaged Rs. 1,300.91** on their first order, one-time buyers **Rs. 1,303.93** — only Rs. 3.02 apart. How much someone spends first tells you nothing about whether they will come back |

## What I found

- The funnel leaks hardest after the first order: 954 of 1,608 first-time buyers (59.33%) never place a second order, a bigger leak than the 1,333 signups (45.32%) who never order at all. A nudge right after the first delivery — a reminder, a small offer on what they just bought — is worth more than buying more signups.
- Referral is the best channel by a big margin: 71.88% of referred signups place a first order, against 47.05% from Instagram and 47.68% from Google Ads. A friend's recommendation already carries trust, so referral money buys buyers while paid ads mostly buy signups that never order.
- How much someone spends on their first order does not predict a second order at all — repeaters averaged Rs. 1,300.91, one-time buyers Rs. 1,303.93. So don't chase bigger first baskets hoping people come back; watch speed instead — the median first order lands in just 3 days, so a signup with no order after a week is probably gone.

## Chart

![Signup funnel](chart.svg)

*Horizontal bar chart: users at each funnel step — 2,941 signed up, 1,608 placed a first order (54.68%), 654 placed a second order (22.24% of signups). What matters: the bar shrinks by almost half at the first step, then by almost two-thirds again — the second step is where the app loses most of its buyers.*

## Python vs SQL approach

| Step | Python (pandas) | SQL (SQLite) |
|------|-----------------|--------------|
| Funnel step counts | boolean columns `has_first` / `has_second`, `.sum()` | `SUM(CASE WHEN first_order_date IS NOT NULL ...)` |
| Drop-off | subtract the step counts | same counts, subtracted in the SELECT |
| Conversion by channel | `groupby("signup_channel")` with missing channel filled as "Unknown" | `GROUP BY COALESCE(signup_channel, 'Unknown')` |
| Days to first order | date subtraction `.dt.days` | `CAST(julianday(first) - julianday(signup) AS INTEGER)` |
| Median days | `statistics.median` on the day gaps | `ROW_NUMBER()` over the gaps + `AVG` of the middle 1–2 rows |
| Conversion by month | signup date `.dt.strftime("%Y-%m")` | `strftime('%Y-%m', signup_date)` |
| Best / worst month | `.idxmax()` / `.idxmin()` | `ROW_NUMBER()` ordered by conversion both ways in one CTE |
| Average first order | `Decimal` half-up from exact integer sums | `CAST((SUM(amount) * 100.0 / COUNT(*) + 0.5) AS INTEGER) / 100.0` |
| Percentages | `Decimal` half-up from exact integers | `CAST((x * 10000.0 / n + 0.5) AS INTEGER) / 100.0` |

## How to run

```bash
python3 python_analysis.py   # pandas version (also saves chart.svg)
python3 sql_analysis.py      # loads the CSV into SQLite and runs queries.sql
```

Both print the same answers. The biggest lesson: **a funnel is just
three counts** — signups, first orders, second orders — and every
other question (which channel, which month, how fast) is the same
three counts cut by one more column.

## What I learned

- Cleaning order matters more than I thought: my scripts filter
  bad rows first and dedupe second, and that order saved one user
  (U1405) — their duplicate copy was clean while the original was
  dirtied, so 2,941 users survived instead of 2,940. If I had
  deduped first, the dirty copy might have won and the user would
  have been lost. Both scripts had to do it in the same order, or
  the answers would not match.
- A funnel makes the business problem obvious in a way a total
  never does: "2,941 signups" sounds healthy, but only 654 people
  ordered twice. One number hides the leak; three numbers show it.
- My guess before running Q6 was that big first orders would come
  back more — the numbers said the opposite: Rs. 1,300.91 vs
  Rs. 1,303.93, basically identical. Checking a guess against the
  data instead of trusting it is the whole point of the exercise.

Tools: Python (pandas) + SQL (SQLite), answers matched.
