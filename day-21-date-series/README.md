# Day 21 — Date Series: Which Days Had No Sales at All?

My general store's sales report only lists days that had orders, so
days with no sales simply vanish from it. How many days in Jan–Mar
2026 actually had zero sales, and what does the full picture look
like when every day in the quarter shows up as a row? The answer
needs a calendar table: build all 90 days first, then join the sales
onto them — a plain GROUP BY would silently drop the quiet days.

## Dataset

`data/orders.csv` — 1,682 rows, 5 columns (`order_id`, `order_date`,
`amount`, `city`, `category`). Orders of an Indian general (kirana)
store, 1 Jan – 31 Mar 2026 (90 days), 8 cities, 5 categories.
Synthetic practice data (generated with Python, seed 21) — no real
store's data, so it is labelled honestly as synthetic. The shop is
closed every Sunday, plus Republic Day (26 Jan), two Saturdays
(10 Jan and 14 Feb, stock-out / family function), Holi (2–3 Mar)
and one more Saturday (21 Mar) — 19 zero-sale days in all.

The file is slightly dirty on purpose: 20 duplicate `order_id` rows,
15 rows with a missing amount, 10 rows with a missing order date,
8 rows with an amount of 0 or less, and 5 rows with a missing city.
Both scripts clean it the same way — drop missing values, drop zero
or negative amounts, dedupe on the id — and after cleaning there are
**1,629 order rows** on **71 sale days**.

## Questions & results

| # | Question | Answer |
|---|----------|--------|
| Q1 | Overview | **90 calendar days, 71 days with sales, 19 zero-sale days (21.11%)**. Total revenue **Rs. 12,57,082**. True daily average **Rs. 13,967.58** vs naive average **Rs. 17,705.38** (only sale days). Best day **20 Jan 2026 (Rs. 30,209)**; worst day with sales **20 Feb 2026 (Rs. 5,916)** |
| Q2 | Zero-sale days by weekday | **Every Sunday was zero (13 of 13)**. Saturday **3 of 13**, Monday **2 of 13**, Tuesday **1 of 13**; Wednesday, Thursday and Friday had no zero days at all |
| Q3 | Longest zero-sale streak | **13 separate streaks**; longest is **3 days, 1–3 Mar 2026** (Sunday + Holi Monday and Tuesday) |
| Q4 | Month by month | Jan: 31 days, 25 sale days, 6 zero days, **Rs. 4,28,819**. Feb: 28 days, 23 sale days, 5 zero days, **Rs. 4,14,846**. Mar: 31 days, 23 sale days, 8 zero days, **Rs. 4,13,417** — March had the most closed days and the lowest true daily average (**Rs. 13,336.03**) |
| Q5 | What the missing days cost | If the 19 zero days had earned the average sale-day revenue, they would have added **Rs. 3,36,402.23 — 26.76% of the quarter's actual revenue** |
| Q6 | The day after a zero-sale day | **13 of the 19 following days had sales**, averaging **Rs. 14,203.00** per day vs **Rs. 17,705.38** on an average sale day — no bounce-back after reopening |

### Zero-sale days by weekday

| Weekday | Days in quarter | Zero-sale days |
|---------|----------------|----------------|
| Monday | 13 | 2 |
| Tuesday | 13 | 1 |
| Wednesday | 12 | 0 |
| Thursday | 13 | 0 |
| Friday | 13 | 0 |
| Saturday | 13 | 3 |
| Sunday | 13 | 13 |

### Month by month

| Month | Calendar days | Sale days | Zero days | Revenue | True daily avg | Naive avg (sale days only) |
|-------|--------------|-----------|-----------|---------|---------------|----------------------------|
| 2026-01 | 31 | 25 | 6 | Rs. 4,28,819 | Rs. 13,832.87 | Rs. 17,152.76 |
| 2026-02 | 28 | 23 | 5 | Rs. 4,14,846 | Rs. 14,815.93 | Rs. 18,036.78 |
| 2026-03 | 31 | 23 | 8 | Rs. 4,13,417 | Rs. 13,336.03 | Rs. 17,974.65 |

## What I found

- The naive average lies by a lot: skipping the zero days pushes the daily average from Rs. 13,967.58 up to Rs. 17,705.38 — 26.76% too high. Any daily target set on the naive number is unachievable on a real calendar, because one day in five earns nothing. The fix is simple: build the calendar first, then join the sales onto it.
- The zero days were not random — every Sunday (13 of them) plus 6 closure days, and the longest gap was the 3-day Holi weekend (1–3 Mar). March looks like the worst month only because it had the most closed days (8); its revenue (Rs. 4,13,417) is barely below January's, so sales did not fall — the shop was simply shut more often.
- There is no bounce-back after a closed day: the 13 sale days right after a zero day averaged Rs. 14,203.00, below the Rs. 17,705.38 sale-day average. That is because the day after a closed Sunday is a Monday, the week's quietest day — reopening does not create a rush, the weekly rhythm matters more than the closure.

## Chart

![Daily revenue, Jan–Mar 2026 — the gaps are the 19 zero-sale days](chart.svg)

*Bar chart: daily revenue for all 90 days of Jan–Mar 2026, with the 19 zero-sale days marked with a red cross on the baseline. What matters: the gaps are the story — a report built from GROUP BY alone would hide every one of them, and the longest gap is the 3-day Holi weekend in early March.*

## Python vs SQL approach

| Step | Python (pandas) | SQL (SQLite) |
|------|-----------------|--------------|
| Clean the orders | `dropna` on date/amount, `amount > 0`, `drop_duplicates("order_id")` | `WHERE order_date IS NOT NULL AND amount IS NOT NULL AND amount > 0` + `ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY rowid)` |
| Build the calendar | `pd.date_range("2026-01-01", "2026-03-31", freq="D")` | Recursive CTE: `WITH RECURSIVE days(sale_date) AS (SELECT DATE('2026-01-01') UNION ALL SELECT DATE(sale_date, '+1 day') ...)` |
| Daily series with zeros | `groupby("order_date").sum().reindex(calendar, fill_value=0)` | `calendar LEFT JOIN cleaned` + `COALESCE(SUM(amount), 0)` |
| Zero days by weekday | `groupby(dayofweek)` on the calendar frame | `GROUP BY strftime('%w', sale_date)` (0 = Sunday) |
| Longest streak | flag flips: `is_zero.ne(is_zero.shift()).cumsum()` as group id | Gaps-and-islands: `ROW_NUMBER() OVER (ORDER BY sale_date) - ROW_NUMBER() OVER (PARTITION BY is_zero ORDER BY sale_date)` |
| Day after a zero day | `daily.shift(1) == 0` mask | `LAG(revenue) OVER (ORDER BY sale_date)` |
| Monthly view | `groupby` on `strftime("%Y-%m")` | `GROUP BY strftime('%Y-%m', sale_date)` |

## What I learned

- A plain GROUP BY order_date silently drops days with no orders — I only saw the gap once I built a calendar table with a recursive CTE and LEFT JOINed the sales onto it. In pandas the same trick is pd.date_range plus reindex, and both give the same 90 rows.
- The longest-streak question needed gaps-and-islands: row_number over all days minus row_number over zero days stays the same inside one streak. It looked like magic at first, but once I saw the two row numbers move together, it clicked.
- Python and SQL agreed on every number to the paisa, including the monthly averages — because both divided the same integer totals by the same calendar-day counts, and the calendar made sure no day was missing from either side.

## Tools

Python (pandas) + SQL (SQLite), answers matched.
