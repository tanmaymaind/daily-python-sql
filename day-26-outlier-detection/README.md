# Day 26 — Outlier Detection: Which Orders Are Lying to Us?

A few orders in our store data look far too big or far too small —
are they real bulk orders, typing mistakes, or fraud-like entries,
and how much do they distort the revenue we report?

## Dataset

`data/orders.csv` — orders of an Indian online store, Oct–Nov 2026
(synthetic practice data, generated with Python, seed 26):

| File | Rows | Columns |
|------|------|---------|
| `orders.csv` | 3,100 | `order_id`, `order_date`, `city`, `category`, `payment_method`, `quantity`, `unit_price`, `order_amount` |

The mess was put in on purpose: 20 exact duplicate rows, 15 rows
with a blank amount, 10 rows with a zero/negative amount, 25
genuine bulk orders (quantity 10–40), 18 typing errors (an extra
zero or two added to the amount only), and 12 tiny Rs. 1–9
test/fraud-like orders. A clean row is the first row per
`order_id` with an amount above zero — that leaves 3,055 orders.
Outliers are kept in on purpose: finding them is the exercise.

The method is the IQR rule: Q1 and Q3 are the 25th and 75th
percentiles, IQR = Q3 − Q1, and anything below Q1 − 1.5×IQR or
above Q3 + 1.5×IQR is flagged as an outlier.

## Questions & results

| # | Question | Answer |
|---|----------|--------|
| Q1 | What are the quartiles and fences for order amount? | **Q1 = Rs. 760.96, median = Rs. 1,831.08, Q3 = Rs. 4,438.15, IQR = Rs. 3,677.18. Fences: below Rs. −4,755.19 or above Rs. 9,953.93** |
| Q2 | How many outliers, and how much money is in them? | **342 of 3,055 orders (11.19%), all on the high side, holding Rs. 1,07,99,605.25 — 63.19% of revenue** |
| Q3 | How much do they distort average order value? | **AOV with outliers = Rs. 5,593.97, without = Rs. 2,318.45 — inflated by 141.28%. The median (Rs. 1,831.08) barely moves** |
| Q4 | Real bulk orders or mistakes? (amount vs quantity × unit_price) | **327 of 342 flagged orders match exactly — genuine orders worth Rs. 69,38,796.85. 15 do not match: they claim Rs. 38,60,808.40 against an expected Rs. 61,421.86** |
| Q5 | What does IQR miss? | **30 orders in total do not match quantity × unit_price, overstating revenue by Rs. 37,64,895.14 net (22.03% of reported revenue). 12 are tiny orders under Rs. 10 that IQR never flags, because the lower fence is negative** |
| Q6 | Where do flagged orders sit? | **Electronics: 259/474 (54.64%). Home & Kitchen: 52/562 (9.25%). Fashion: 22/755 (2.91%). Beauty: 3/359 (0.84%). Grocery: 6/905 (0.66%)** |

The 5 biggest flagged orders tell the story in miniature: order
263042 billed Rs. 32,26,266.00 for 3 × Rs. 10,754.22 (a ×100 typing
error), while order 263014 billed Rs. 1,78,349.20 for
40 × Rs. 4,458.73 — a real bulk order that must not be deleted.

## What I found

- Never delete outliers blindly. The 342 flagged orders are only
  11.19% of orders but 63.19% of revenue, and 327 of them are
  genuine — deleting "outliers" would delete most of the business.
  Flagging is the start of the investigation, not the answer.
- The real damage is small in count, huge in money: just 30
  mismatched orders overstate reported revenue by
  Rs. 37,64,895.14 — 22.03% of everything we report. One ×100
  typing error (order 263042) alone adds about Rs. 31.94 lakh of
  revenue that does not exist. A simple validation rule at entry
  time — amount must equal quantity × unit_price — would have
  stopped all 30.
- One global fence punishes expensive categories: 54.64% of
  Electronics orders get flagged just because electronics cost
  more, while Grocery flags 0.66%. And because amounts are
  right-skewed, the lower fence goes negative, so Rs. 1–9 test
  orders sail through. IQR works best per category, paired with a
  direct cross-check like quantity × unit_price.

![Box plot of order amounts](chart.svg)

*Box plot of all 3,055 order amounts (log scale): the box is the
middle 50% of orders, the red line inside is the median, and the
red dots past the upper fence (Rs. 9,953.93) are the 342 flagged
orders — most are real money, a few are lies.*

## What I learned

IQR is easy in pandas (`quantile`) but SQLite has no percentile
function, so I rebuilt the same linear-interpolation formula by
hand in SQL: rank every amount with `ROW_NUMBER()`, take position
p × (n − 1), and interpolate between the two neighbouring values.
Both scripts then printed identical answers. One trap on the way:
as a VIEW, SQLite re-ran the whole ranking for every row and the
script took minutes — making `ranked` and `quartiles` TEMP TABLEs
(computed once) brought it back under a second. The bigger lesson is
that an outlier is a question, not a verdict — the fence found the
suspicious orders, but only the quantity × unit_price cross-check
could separate real bulk orders from typing errors.

**Tools:** Python (pandas) + SQL (SQLite), answers matched.
