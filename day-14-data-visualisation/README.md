# Day 14 — Data Visualisation: One Bar, One Line, One Scatter, One Histogram

We have 2,430 orders from an Indian online retail store (Jan–Nov
2026) — which chart shows what, and what does each one tell us about
the business? Today is a charts day: one bar chart, one line chart,
one scatter plot and one histogram, each answering a different
business question, with a line on when to use which chart.

## Dataset

`data/orders.csv` — 2,430 rows, 11 columns (`order_id`,
`order_date`, `customer_id`, `product`, `category`, `city`,
`quantity`, `unit_price`, `discount_pct`, `amount`,
`payment_method`). An Indian online retail store's orders, Jan–Nov
2026, 5 categories (Electronics, Grocery, Clothing, Home & Kitchen,
Beauty) and 8 cities. Synthetic practice data (generated with
Python, seed 14) — no real store's data, so it is labelled honestly
as synthetic.

The file is slightly dirty on purpose: 25 rows with a missing amount,
20 with a missing city, 15 with a missing payment method, 20 rows
with amount <= 0, 15 rows with quantity <= 0, and 30 duplicate
`order_id` rows. Both scripts clean it the same way — drop missing
amounts, drop amount/quantity <= 0, dedupe on `order_id` — and 15
clean orders still have no payment method recorded (kept, they just
cannot be grouped by payment method). After cleaning: **2,340
orders, total revenue Rs. 1,97,99,994.41**.

## Questions & results

| # | Question | Chart | Answer |
|---|----------|-------|--------|
| Q1 | Which category earns the most? | Bar | **Electronics Rs. 1,61,45,927.57 (81.55%)** from 674 orders; Home & Kitchen Rs. 14,35,876.80 (7.25%); Clothing Rs. 10,89,413.69 (5.50%); Grocery Rs. 8,45,524.26 (4.27%) from 584 orders; Beauty Rs. 2,83,252.09 (1.43%) |
| Q2 | Is revenue growing month by month? | Line | **No steady growth.** Best: May 2026, Rs. 21,74,271.05 (234 orders). Worst: June 2026, Rs. 15,06,126.06 (190 orders). Jan Rs. 18,87,155.11 -> Nov Rs. 17,11,216.57, **down 9.32%**. Revenue bounces between Rs. 15 lakh and Rs. 21.7 lakh all year |
| Q3 | Do bigger baskets (more units) mean more money? | Scatter | **No — the opposite.** Correlation quantity vs amount is **-0.3245**. Grocery orders carry 5.6 units on average but only Rs. 1,447.82; Electronics orders carry 1.0 unit but Rs. 23,955.38 |
| Q4 | What does a typical order look like? | Histogram | **Mean order Rs. 8,461.54, median order Rs. 2,540.67** — the mean is 3.33x the median. Smallest order Rs. 98.86, largest Rs. 49,547.34. 490 orders under Rs. 1,000 (20.94%), 1,107 between Rs. 1,000–5,000 (47.31%), 350 between Rs. 5,000–20,000 (14.96%), 393 at Rs. 20,000 and above (16.79%) |
| Q5 | How do customers pay? | Table | **UPI Rs. 91,59,715.93 (46.26%)**, 1,073 orders; Cash on Delivery Rs. 43,56,529.63 (22.00%); Card Rs. 43,15,222.32 (21.79%); Net Banking Rs. 18,74,744.77 (9.47%). 15 orders have no payment method recorded (Rs. 93,781.76) |

## What I found

- Electronics is the whole business on the bar chart: 81.55% of the revenue from only 28.8% of the orders, while Grocery brings 584 orders (25.0%) but only 4.27% of the money. A bar chart makes this obvious in one look — if Electronics stock runs out, revenue falls off a cliff, so protect that category's stock first, and do not judge Grocery by revenue, because its job is footfall, not money.
- The line chart shows there is no growth trend to celebrate: revenue bounces between Rs. 15.06 lakh (June) and Rs. 21.74 lakh (May) with no steady climb, and November is 9.32% below January. So the question is not "how fast are we growing" but "why do May and July spike and June dip" — I would check what sale or festival ran in those months before ordering stock the same way next year.
- Two charts corrected my first guess: the scatter plot shows quantity vs amount is **-0.3245** — more units does not mean more money, because Grocery orders carry 5.6 units at Rs. 1,447.82 average while Electronics orders carry 1 unit at Rs. 23,955.38. And the histogram shows the typical order is **Rs. 2,540.67, not the Rs. 8,461.54 average** — 68.25% of all orders are under Rs. 5,000. Anyone offering "buy more units, get a discount" would be discounting the wrong thing — discount by amount, not by units.

## When to use which chart

| Chart | Use it when the question is... | Day 14 example |
|-------|-------------------------------|----------------|
| Bar chart | "Which group is biggest?" — comparing values across categories | Revenue by category (Q1) |
| Line chart | "Is it going up or down?" — change over time | Monthly revenue, Jan–Nov (Q2) |
| Scatter plot | "Do these two numbers move together?" — relationship between two numbers | Quantity vs amount (Q3) |
| Histogram | "What is typical, and how spread out is it?" — shape of one number | Distribution of order amounts (Q4) |

Short rule I will keep: **biggest → bar, over time → line, two
numbers together → scatter, one number's shape → histogram.** A
table answers "how much exactly", a chart answers "what is going
on" — use the chart to find the story, then the table for the exact
number.

## Charts

### Bar — revenue by category

![Revenue by category](chart_bar.svg)

Electronics earns most by far — Rs. 1.61 Cr, more than the other
four categories put together (Rs. 36.54 lakh). The bar chart makes
the gap impossible to miss.

### Line — monthly revenue

![Monthly revenue, Jan-Nov 2026](chart_line.svg)

Monthly revenue bounces between Rs. 15.06 lakh and Rs. 21.74 lakh
with no steady climb — May and July are the peaks, June is the dip.
A line chart is the only one of the four that shows this up-and-down
over time.

### Scatter — quantity vs amount

![Quantity vs amount](chart_scatter.svg)

More units does not mean more money (r = -0.3245). The green Grocery
dots sit at high quantity and low amount, the red Electronics dots at
quantity 1 and high amount — colouring the dots by category is what
makes the negative correlation make sense.

### Histogram — order amounts

![Order amounts are right-skewed](chart_histogram.svg)

Order amounts are right-skewed — most orders are small, a few are
huge. The dashed orange line is the median (Rs. 2,540.67), the red
line is the mean (Rs. 8,461.54). Every order fits inside the
Rs. 50,000 right edge (largest order Rs. 49,547.34), and 68.25% of
orders sit under Rs. 5,000.

## Python vs SQL approach

| Step | Python (pandas) | SQL (SQLite) |
|------|-----------------|--------------|
| Shape & missing values | `df.shape`, `df[col].isna().sum()` | `COUNT(*)`, `COUNT(*) - COUNT(col)` per column |
| Cleaning | `dropna` on `amount`, filter `amount > 0` and `quantity > 0`, `drop_duplicates("order_id")` | `valid` view with the same `WHERE`, `cleaned` view with `ROW_NUMBER() OVER (PARTITION BY order_id)` keeping `rn = 1` |
| Q1 bar data | `groupby("category")["amount"].sum()` | `GROUP BY category` with `SUM(amount)` |
| Q2 line data | `pd.to_datetime(...).dt.strftime("%Y-%m")` + groupby | `strftime('%Y-%m', order_date)` + `GROUP BY` |
| Q3 scatter + correlation | `df["quantity"].corr(df["amount"])` | Pearson formula from `SUM / COUNT` aggregates, rounded to 4 decimals |
| Q4 histogram + median | `mean()`, `median()` in integer paise (see What I learned) | `AVG / MIN / MAX`, median via `ROW_NUMBER()` on integer paise — SQLite has no MEDIAN function |
| Q5 payment method | `groupby("payment_method")["amount"].sum()` (NaN group dropped, counted separately) | `GROUP BY payment_method` with `WHERE payment_method IS NOT NULL`, plus a separate count of the 15 missing ones |
| Charts | matplotlib, `Agg` backend, saved as SVG | SQL only produces the numbers — the charts are drawn from the pandas run |

## What I learned

- **The median had a one-paisa mismatch, and the cause was binary
  floats.** The two middle amounts are 2540.17 and 2541.16, whose
  exact average is 2540.665. A float average of those two is
  2540.664999... in binary, so SQLite `ROUND()` gave 2540.66 while
  my Python `Decimal` half-up rounding gave 2540.67. I fixed it by
  computing the median in integer paise on both sides — average the
  two middle paise values (254066.5) and round that — and now both
  print 2540.67.
- **I made the same semicolon-in-a-comment mistake as Day 13.**
  My SQL runner splits on `;`, so a `;` inside a comment line
  (`table; rows with no payment method...`) broke the next query
  into pieces and the run crashed. I removed the `;` from the
  comment and the run passed. Lesson, again: never put `;` in SQL
  comments.
- **Picking the right chart matters more than making it pretty.**
  The scatter plot's negative correlation looked wrong until I
  coloured the dots by category — then the story was obvious.
  A chart is only useful if it matches the question: biggest → bar,
  over time → line, two numbers together → scatter, one number's
  shape → histogram.

## How to run

```bash
python3 python_analysis.py   # pandas version (also saves the 4 charts as SVG)
python3 sql_analysis.py      # loads the CSV into SQLite and runs queries.sql
```

Both print the same answers. The biggest lesson: **a table tells
you how much exactly, a chart tells you what is going on — pick the
chart that matches the question, then read the exact number from
the table.**

Tools: Python (pandas) + SQL (SQLite), answers matched.
