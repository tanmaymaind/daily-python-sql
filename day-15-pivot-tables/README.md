# Day 15 — Pivot Tables: Region × Category

An electronics chain sells across 4 regions (West, North, South, East)
— which region sells what, and where should it push stock next? A
pivot table turns the long list of orders into a grid — categories
down the side, regions across the top — so the pattern jumps out at
once: `pivot_table` in pandas, and conditional aggregation
(`SUM(CASE WHEN ...)`) in SQLite, which has no `PIVOT` keyword.

## Dataset

`data/sales.csv` — 1,230 rows, 8 columns (`order_id`, `date`,
`region`, `city`, `category`, `product`, `qty`, `unit_price`). An
Indian electronics retail chain's orders, Jan–Nov 2026, 4 categories
(Mobile, Laptop, Accessories, Home Appliances) and 12 cities in 4
regions. Synthetic practice data (generated with Python, seed 15) —
no real store's data, so it is labelled honestly as synthetic.
`revenue = qty × unit_price` is computed in the scripts, not stored.

The file is slightly dirty on purpose: 25 rows with a missing
`unit_price`, 20 rows with `qty <= 0`, 30 duplicate `order_id` rows,
and 15 rows with a missing city. Both scripts clean it the same way
— drop missing prices, drop bad quantities, dedupe on `order_id` —
and the 15 rows with no city are kept, because their region is still
known. After cleaning: **1,156 orders, total revenue Rs. 6,98,34,210**.

## Questions & results

| # | Question | Answer |
|---|----------|--------|
| Q1 | Revenue pivot: region × category | **West is the biggest region: Rs. 2,26,97,315 (32.50%)**, then North Rs. 1,76,90,044, South Rs. 1,67,61,672, East Rs. 1,26,85,179. Mobile leads overall (Rs. 3,08,60,629, 44.19%), just ahead of Laptop (Rs. 2,95,32,780, 42.29%). Biggest single cell: West Laptop Rs. 1,06,18,490; smallest: East Accessories Rs. 4,64,000 |
| Q2 | Units sold pivot: region × category | **3,280 units in total. Accessories move the most units (1,603, 48.87%)** but earn the least (see Q1) — cheap items sell in volume, expensive ones in value. West sold the most units (953), East the fewest (620) |
| Q3 | Average order value pivot: region × category | Highest cell: **West Laptop Rs. 1,01,128.48 per order**, then South Laptop Rs. 1,00,464.87. Mobile averages Rs. 70,994–75,645 everywhere. Accessories average only Rs. 8,753.84–9,717.92 — about a tenth of a Laptop order |
| Q4 | Best month for each category | Mobile: **Aug 2026 (Rs. 34,74,935)**; Laptop: **Mar 2026 (Rs. 34,33,990)**; Accessories: Jan 2026 (Rs. 3,21,484); Home Appliances: **Oct 2026 (Rs. 10,73,022)** — the October festival-season month |
| Q5 | Top category's share of each region's revenue | **West: Laptop 46.78%** (Rs. 1,06,18,490 of Rs. 2,26,97,315); **North: Mobile 50.62%**; **South: Laptop 45.55%**; **East: Mobile 43.53%** — the west and south are Laptop regions, the north and east are Mobile regions |
| Q6 | Revenue growth H1 (Jan–Jun) → H2 (Jul–Nov) per category | Raw totals all fall: Accessories **−31.45%** (Rs. 15,34,429 → Rs. 10,51,892), Laptop −15.34%, Mobile −11.36%, Home Appliances −3.37%. But H2 is only 5 months against H1's 6 — per month, Mobile is actually **+6.36%** and Home Appliances **+15.95%**; only Accessories truly fell (−17.74% per month) |

## What I found

- The chain is really two different businesses by region: West and South are Laptop regions (Laptop is 46.78% of West's revenue and 45.55% of South's), while North and East are Mobile regions (Mobile is 50.62% of North's revenue). One national stock plan would overstock Laptops in the north and Mobiles in the west — each region should be stocked to its own lead category first.
- Accessories look busy but earn almost nothing: 1,603 units is 48.87% of everything sold, but only Rs. 25,86,321 — 3.70% of the money. Their job is to ride along with a phone or laptop sale, not to carry revenue on their own, so judge them on attach rate, not on revenue.
- The H1 → H2 comparison nearly fooled me: every category's raw total fell, but H2 has one month less than H1. Per month, Mobile (+6.36%) and Home Appliances (+15.95%) actually grew, and only Accessories truly shrank (−17.74%). Always check that the two periods you compare are the same length before calling something a fall.

## Chart

![Revenue by region and category](chart.svg)

*Grouped bar chart: revenue by region, split by category. What matters: in every region the Mobile and Laptop bars tower over Accessories and Home Appliances, and West's Laptop bar (Rs. 1.06 Cr) is the tallest single bar — the chain's money sits in two categories in two regions.*

## Python vs SQL approach

| Step | Python (pandas) | SQL (SQLite) |
|------|-----------------|--------------|
| Pivot grid | `df.pivot_table(index=..., columns=..., values=..., aggfunc="sum")` | `SUM(CASE WHEN <condition> THEN <value> ELSE 0 END)` per column |
| Row/column totals | `margins=True, margins_name="Total"` | `UNION ALL` a `Total` row built from the same `SUM`s |
| Month / half from date | `df["date"].dt.strftime("%Y-%m")`, month `<= 6` → H1 | `strftime('%Y-%m', date)`, `CAST(strftime('%m', date) AS INTEGER)` |
| Best per group | pivot, then `.idxmax(axis=1)` | CTE + `ROW_NUMBER() OVER (PARTITION BY category ORDER BY revenue DESC)` |
| Share of a total | pivot, then `.div(region_total, axis=0) * 100` | CTEs for region-category and region totals, then `revenue * 100.0 / total` |
| Average inside a pivot cell | `aggfunc="mean"` | `SUM(...) * 100.0 / COUNT(...)`, rounded half-up (see Rounding note) |
| Growth % | `(h2 - h1) / h1 * 100` | `(h2_revenue - h1_revenue) * 100.0 / h1_revenue` |

## Rounding note

Averages and percentages are rounded to 2 decimals in both scripts,
half-up from the exact integer sum / count. Python uses
`decimal.Decimal` on the integer sums; SQL uses
`CAST((sum * 100.0 / count + 0.5) AS INTEGER) / 100.0` (sign-aware
for the negative growth percentages). I needed this because plain
`ROUND()` disagreed by one paisa while testing: North Accessories
averages exactly Rs. 8,895.525, and SQLite's float `ROUND` gave
8,895.52 while Decimal half-up gives 8,895.53. Same lesson as Day 9:
when a value lands exactly on a .xx5, floats round differently in
the two engines, so round from the exact integers instead.

## How to run

```bash
python3 python_analysis.py   # pandas version (also saves chart.svg)
python3 sql_analysis.py      # loads the CSV into SQLite and runs queries.sql
```

Both print the same answers. The biggest lesson: **a pivot is just a
`GROUP BY` turned sideways** — pandas hides the mechanics behind
`pivot_table`, while SQL makes them explicit with one `CASE WHEN`
per column, and `margins`/`UNION ALL` adds the totals row. And a
pivot only answers the question you ask it — comparing two periods
of different lengths in the same grid quietly lies to you.

## What I learned

- A pivot table is the fastest way to see "which region sells what"
  — one grid replaced six separate GROUP BY queries, and the
  region-split lead categories (Laptop west/south, Mobile north/east)
  only showed up once the data was sideways.
- SQLite has no PIVOT, and `ORDER BY` on a `UNION ALL` cannot use a
  `CASE` expression directly — I had to wrap the union in a subquery
  first, which was a small but real SQL gotcha.
- The one-paisa rounding mismatch came back (Day 9 all over again):
  North Accessories averages exactly Rs. 8,895.525, and the two
  engines rounded it differently. Fixed it the same way — round
  half-up from the exact integer sum and count on both sides — and
  now every number matches.

Tools: Python (pandas) + SQL (SQLite), answers matched.
