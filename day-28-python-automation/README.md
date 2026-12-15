# Day 28 - Python Automation

Every month someone sends me a messy orders file and I clean it by
hand in Excel. Can one Python script do the full job itself - read
the CSV, clean it, build the summary and save it to a file?

## Dataset

`data/orders.csv` - orders of an Indian online store, Oct-Nov 2026
(synthetic practice data, made with Python, seed 28):

| File | Rows | Columns |
|------|------|---------|
| `orders.csv` | 1,825 | `order_id`, `order_date`, `customer_id`, `city`, `category`, `product`, `status`, `quantity`, `amount` |

The file is messy on purpose, like a real monthly file: 25 duplicate
orders, 31 rows with a missing or wrong amount, 18 rows with no
city, and city/status written in different ways (`mumbai`,
`MUMBAI`, ` Mumbai `). The script fixes all of this itself:
duplicates removed, bad amounts removed, spelling fixed, missing
city filled as `Unknown`. That leaves 1,769 clean orders. Only
`Delivered` orders count as revenue.

Running `python python_analysis.py` does everything in one go and
saves `summary_report.csv` (27 rows: cleaning counts, totals,
city and category revenue, returns, best product and best day)
plus `chart.svg`. Next month, only the CSV changes - the script
stays the same.

## Questions and answers

| # | Question | Answer |
|---|----------|--------|
| Q1 | Total revenue and average order value? | **1,494 delivered orders, revenue Rs. 24,86,764, average order value Rs. 1,664.50** |
| Q2 | Which cities bring the money? | **Mumbai Rs. 7,36,743 (29.63%), Pune Rs. 4,69,009 (18.86%), Delhi Rs. 4,54,561 (18.28%) - top 3 cities are 66.77% of revenue** |
| Q3 | Which categories sell? | **Electronics Rs. 14,10,033 (56.70%), Fashion Rs. 5,72,545 (23.02%), Home Rs. 3,16,055 (12.71%), Grocery 3.80%, Beauty 3.77%** |
| Q4 | How much do returns cost? | **144 returned orders (8.79% of shipped orders), Rs. 2,10,823 came back; 131 orders were cancelled** |
| Q5 | Best product? | **Smart Watch - Rs. 5,75,856 from 144 units, alone 23.16% of all revenue** |
| Q6 | Best day, and Oct vs Nov? | **Best day 2026-10-25 with Rs. 92,490. Nov Rs. 12,89,579 vs Oct Rs. 11,97,185 (+7.72%), even though November has one day less** |

## What I found

- Cleaning is not a small step. If I had just summed the raw file,
  revenue would show Rs. 25,11,012 - Rs. 24,248 too much, because
  of duplicate orders and wrong amounts. The script removes those
  56 bad rows (3.07% of the file) every time, the same way, so the
  monthly number can be trusted.
- The store depends on very few things: Electronics is 56.70% of
  revenue, one product (Smart Watch) is 23.16%, and 3 cities are
  66.77%. If Smart Watch stock or Mumbai delivery has a problem,
  the whole month suffers. A second strong product would make the
  business safer.
- November grew 7.72% over October with one day less, so daily
  revenue grew about 11.31% (Rs. 38,619/day to Rs. 42,986/day).
  Growth is real, not just a longer month. Returns are the leak
  to watch: 8.79% of shipped orders came back, worth Rs. 2,10,823.

![Revenue by category](chart.svg)

*Delivered revenue by category (Rs. lakh): Electronics at about
Rs. 14.1 lakh is bigger than all other categories together, which
is the main risk in this store.*

## What I learned

Automation is mostly writing the cleaning rules once, clearly:
remove duplicates, drop bad amounts, fix spelling, fill missing
city. After that the same script runs on any month's file and
saves the summary itself - no copy-paste, no missed step. Two
small things came up: summary values first saved as `1825.0`
because one column mixed whole numbers and decimals, so I saved
them as text; and SQL needed `TRIM` plus first-letter-upper,
rest-lower to fix city spelling the same way pandas `str.title()`
does. Python and SQL answers matched exactly.

**Tools:** Python (pandas) + SQL (SQLite), answers matched.
