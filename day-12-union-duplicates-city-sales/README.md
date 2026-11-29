# Day 12 — UNION and Duplicates: Merging Two City Sales Files

We merged the Mumbai and Pune sales files into one report — but how
many orders are counted twice, and what is our real revenue? Both
files came from the same store chain, and the same order was recorded
in both files more than once. If I had just added the two files
together, the revenue would have looked almost 10% bigger than it
really is. Today is about UNION vs UNION ALL, and about catching
duplicate orders properly.

## Dataset

`data/mumbai_sales.csv` — 618 rows, 9 columns (`order_id`,
`order_date`, `customer_name`, `product`, `category`, `city`,
`quantity`, `unit_price`, `amount`). `data/pune_sales.csv` — 612
rows, same columns. An Indian store's orders, Jan–Nov 2026, 5
categories (Electronics, Grocery, Clothing, Home & Kitchen, Beauty).
Synthetic practice data (generated with Python, seed 42) — no real
store's data, so it is labelled honestly as synthetic.

The files are slightly dirty on purpose, and both scripts clean them
the same way: 12 rows with a missing amount, 8 rows with amount <= 0
(wrong entries), 50 duplicate `order_id` rows, and 6 rows with a blank
customer name (kept — a missing name does not change revenue). After
cleaning: **1,160 unique orders**.

## Questions & results

| # | Question | Answer |
|---|----------|--------|
| Q1 | Rows in each file, and the UNION ALL total | Mumbai 618 + Pune 612 = **1,230 rows** stacked |
| Q2 | How many order_ids appear more than once? | **50 order_ids**, each appearing exactly twice — 50 extra rows |
| Q3 | UNION vs UNION ALL — how many unique orders really? | UNION ALL keeps 1,210 rows; UNION (exact-row dedupe) keeps 1,161; dedupe on `order_id` gives the real **1,160** |
| Q4 | How much revenue was double-counted? | Raw total **Rs. 1,59,48,201** vs real **Rs. 1,44,55,654** — **Rs. 14,92,547 double-counted (9.36%)** |
| Q5 | Revenue by city, raw vs clean | Mumbai raw Rs. 86,60,442 → clean Rs. 74,14,530 (Rs. 12,45,912 double-counted); Pune raw Rs. 72,87,759 → clean Rs. 70,41,124 (Rs. 2,46,635). Mumbai is still bigger after cleaning — Rs. 74,14,530, 51.29% of real revenue |
| Q6 | Which category has the most duplicate orders? | **Beauty — 14** of the 50 duplicated orders, then Electronics 11, Grocery 10, Home & Kitchen 8, Clothing 7 |

## What I found

- Almost 1 in every 10 rupees in the merged report was fake: Rs. 14,92,547 of the Rs. 1,59,48,201 raw total (9.36%) was the same orders counted twice. Anyone who reported the stacked total would have overstated revenue by nearly Rs. 15 lakh — so merging files without deduping first is not a small mistake, it changes the headline number.
- Most of the double-counting came from Mumbai: Rs. 12,45,912 of the Rs. 14,92,547 duplicated revenue sits in Mumbai rows, because 35 of the 50 duplicated orders are Mumbai orders that were also recorded in the Pune file. The Pune file is not a clean Pune-only file — it carries Mumbai's orders too, so "which file it came from" is not the same as "which city made the sale".
- UNION alone does not catch every duplicate. It removed 49 rows but missed one: order ORD-1205 appears twice with the same amount (Rs. 1,596) but once with a blank customer name, so the two rows are not exactly equal and UNION keeps both. The safe fix is to dedupe on the business key (`order_id`), not on the whole row.

## Python vs SQL approach

| Step | Python (pandas) | SQL (SQLite) |
|------|-----------------|--------------|
| Stack files | `pd.concat([mumbai, pune])` (= UNION ALL) | one table, Mumbai rows first then Pune, with a `seq` column keeping the order |
| Cleaning | `dropna` on `amount`, filter `amount > 0`, `drop_duplicates("order_id")` | `valid` view: `WHERE amount IS NOT NULL AND amount > 0`; `cleaned` view: `ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY seq)` keeping `rn = 1` |
| Q1 file counts | `len()` of each frame | `COUNT(*)` with `WHERE source_file = ...`, plus `UNION ALL` total |
| Q2 duplicate ids | `duplicated(subset=["order_id"], keep=False)` | `GROUP BY order_id HAVING COUNT(*) > 1` |
| Q3 UNION vs UNION ALL | `drop_duplicates()` on the whole frame | `UNION` of the full column list vs `UNION ALL` count vs `cleaned` count |
| Q4 double-counted | `raw["amount"].sum() - clean["amount"].sum()` | `SUM(amount)` on `valid` minus `SUM(amount)` on `cleaned` |
| Q5 city revenue | `groupby("city")["amount"].sum()` on raw and clean | two grouped subqueries joined on `city` |
| Q6 dupes by category | duplicated ids, `drop_duplicates`, `groupby("category")` | `cleaned` joined to the duplicated-ids list, `GROUP BY category` |

## Chart

![Raw vs real revenue by city](chart.svg)

Raw vs real revenue by city (red = stacked total with duplicates,
blue = after deduping on `order_id`). Mumbai's red bar is inflated by
Rs. 12,45,912 of double-counted orders; Pune's by only Rs. 2,46,635.
After cleaning, Mumbai is still ahead — but only just (51.29% of real
revenue, not the bigger gap the raw numbers suggested).

## What I learned

- **UNION removes exact duplicate rows; UNION ALL keeps everything.**
  That sounds like UNION fixes duplicates, but it only works when the
  two rows are identical in every column. One blank customer name was
  enough for UNION to miss a duplicate, so now I dedupe on the key
  that actually identifies an order (`order_id`) instead of trusting
  the whole row.
- **Keep the file order when you dedupe.** In pandas I concat Mumbai
  first and keep the first copy; in SQL I do the same with
  `ROW_NUMBER() ... ORDER BY seq`. Both keep the same row, which is
  why the two scripts agree on every number — including the city
  totals, where keeping the other copy would have moved revenue
  between cities.
- **No rounding mismatch this time.** All amounts are whole rupees
  (quantity × unit price), so pandas and SQLite agree exactly on
  every total, including the 9.36% double-counted share.

## How to run

```bash
python3 python_analysis.py   # pandas version (also saves chart.svg)
python3 sql_analysis.py      # loads the CSVs into SQLite and runs queries.sql
```

Both print the same answers. The biggest lesson: **stacking two
files is easy — trusting the stacked total is the mistake. Dedupe on
the business key first, then add.**
