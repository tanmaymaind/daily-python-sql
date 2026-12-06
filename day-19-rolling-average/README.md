# Day 19 — Rolling Average: Is My Shop Actually Growing, or Is It Just a Good Week?

My online grocery store's daily revenue jumps up and down — one day
Rs. 29,379, another day Rs. 3,401. Looking at single days tells me
nothing: a good day could be luck and a bad day could be a holiday.
A **7-day rolling average** smooths out those daily jumps and shows
the real trend underneath — is the business actually growing, or am
I just having a good week?

## Dataset

`data/orders.csv` — 2,460 rows, 5 columns (`order_id`,
`order_date`, `amount`, `city`, `category`). Orders of an Indian
online grocery store, 1 Jan – 29 Jun 2026 (180 days), 10 cities,
5 categories. Synthetic practice data (generated with Python, seed
19) — no real store's data, so it is labelled honestly as synthetic.

The file is slightly dirty on purpose: 25 duplicate `order_id`
rows, 15 rows with a missing order date, 12 rows with a missing
amount, 8 rows with a negative amount, and 5 rows with amount 0.
Both scripts clean it the same way — drop missing dates, drop
missing amounts, drop amounts of 0 or less, dedupe on `order_id` —
and after cleaning there are **2,395 orders**.

One more thing about the data: the shop stayed shut on 8 days
(stock-taking and local holidays), so those are real zero-sale
days — not missing data. The daily series is built on a complete
180-day calendar, so a shut day counts as Rs. 0 revenue instead of
being skipped. That choice matters a lot — see Q6.

## Questions & results

| # | Question | Answer |
|---|----------|--------|
| Q1 | Overview | **Rs. 21,08,320 total revenue over 180 days; 172 days with sales, 8 zero-sale days.** Average daily revenue **Rs. 11,712.89**; best day **21 Jun 2026 (Rs. 29,379)**; worst day with sales **8 Jun 2026 (Rs. 3,401)** |
| Q2 | First week vs last week | 7-day rolling average: first full week (ending 7 Jan) **Rs. 10,550.14**; last week (ending 29 Jun) **Rs. 14,187.43** — up **Rs. 3,637.29 (34.48%)** |
| Q3 | Daily vs its own trend | On **90 of 174 days (51.72%)** daily revenue was above its own 7-day rolling average. Biggest spike **21 Jun 2026 — daily Rs. 29,379 vs rolling Rs. 16,183.86 (Rs. 13,195.14 above trend)** |
| Q4 | Best and worst 7-day windows | Best window ends **6 Jun 2026 (Rs. 16,750.86 average per day)**; worst window ends **25 Apr 2026 (Rs. 7,724.14)** |
| Q5 | Weekend vs weekday | Weekend days average **Rs. 13,794.87** per day, weekdays **Rs. 10,867.09**; weekends bring **34.02%** of all revenue |
| Q6 | What zero-sale days do to the trend | Skipping the 8 shut days instead of counting Rs. 0 **overstates the rolling average on 48 of 166 days — by Rs. 3,603.86 at most, on 13 Jun 2026 (Rs. 13,962.29 vs Rs. 10,358.43)**. At the end of the series both agree (Rs. 14,187.43) because the last 7 days had no closure |

## What I found

- The shop is genuinely growing, not just having a good week: the 7-day rolling average rose 34.48% from the first week (Rs. 10,550.14) to the last week (Rs. 14,187.43). Daily revenue is noisy — the best day (Rs. 29,379) is more than 8x the worst day (Rs. 3,401) — but the trend line underneath climbs the whole way.
- Weekends are the engine: weekend days average Rs. 13,794.87 against Rs. 10,867.09 on weekdays, and weekends bring 34.02% of all revenue from only 28.89% of the days. Stocking up before Saturday and keeping delivery slots open on Sunday is worth more than any weekday offer.
- Averages lie when days go missing: if I had skipped the 8 shut days instead of counting them as Rs. 0, the rolling average would look up to Rs. 3,603.86 higher than it really is (13 Jun, right after a closure). A trend built on skipped days flatters the business — the calendar has to be complete first, then the average.

## Chart

![Daily revenue vs 7-day rolling average](chart.svg)

*Line chart: pale daily revenue jumping up and down, with the bold 7-day rolling average cutting through the middle and climbing from about Rs. 10,550 in January to Rs. 14,187 in June. The dashed marker shows the best 7-day window ending 6 Jun 2026 (Rs. 16,750.86/day). What matters: the daily line is noise, the rolling line is the business — and the rolling line goes up.*

## Python vs SQL approach

| Step | Python (pandas) | SQL (SQLite) |
|------|-----------------|--------------|
| Clean the orders | `dropna` on date/amount, `amount > 0`, `drop_duplicates("order_id")` | `WHERE order_date IS NOT NULL AND amount IS NOT NULL AND amount > 0` + `ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY rowid)` |
| Complete calendar | `pd.date_range("2026-01-01", "2026-06-29")`, `reindex(fill_value=0)` | recursive CTE `days` from 2026-01-01 to 2026-06-29, `LEFT JOIN` daily sums with `COALESCE(..., 0)` |
| Daily revenue | `groupby("order_date")["amount"].sum()` | `GROUP BY sale_date`, `SUM(CAST(amount AS INTEGER))` |
| 7-day rolling average | `daily.rolling(7).mean().round(2)` (first 6 days NaN) | `AVG(revenue) OVER (ORDER BY sale_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)`, only when `rn >= 7` |
| Weekend vs weekday | `daily.index.dayofweek >= 5` | `strftime('%w', sale_date) IN ('0', '6')` |
| Skipping zero days (Q6) | rolling over `daily[daily > 0]`, compared day-by-day with the calendar rolling | `skip_rolling` view — same window function over order-days only, joined to `rolling` on date |

## How to run

```bash
python3 python_analysis.py   # pandas version (also saves chart.svg)
python3 sql_analysis.py      # loads the CSV into SQLite and runs queries.sql
```

Both print the same answers. The biggest lesson: **a rolling average
is only honest on a complete calendar** — skip the zero days and the
trend flatters you.

## What I learned

- My first version of Q6 was useless: with no zero-sale days in the
  data, skipping them changed nothing (gap Rs. 0.00). I had to go
  back and build 8 real shut days into the dataset — a trend question
  needs the awkward days in the data, or there is nothing to learn
  from it.
- My SQL runner kept breaking on semicolons inside `--` comments
  (the first version split the file on `;` before stripping
  comments). I fixed it by stripping comment lines first and
  carrying the `-- Qn` marker through as a sentinel, so the runner
  works no matter what the comments say.
- The window function order matters: in my first Q6 query I filtered
  to the last order-day and *then* took the window average, so it
  returned one day's revenue instead of a 7-day average. The window
  has to be computed on the full series first, and only then do you
  pick the row you want — same mistake in pandas would be filtering
  before `.rolling(7)`.

Tools: Python (pandas) + SQL (SQLite), answers matched.
