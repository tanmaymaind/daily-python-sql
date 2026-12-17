# Day 30 - Summary Project

If I run one full year of my online store through the complete
flow - cleaning, Python, SQL and charts - where does the money
really come from, and what should I fix first?

This is the last day of the 30-day series, so it uses everything
together: data cleaning, pandas groupby, SQL views and GROUP BY,
and four charts.

## Dataset

`data/store_orders.csv` - one year (Jan-Dec 2025) of orders for
an Indian online store. This is synthetic practice data made
with `make_dataset.py` (seed 30, so the same file is made every
run). Festive months (Oct-Nov) have more orders, Fashion and
Beauty get returned more, and some dirty rows are added on
purpose, like a real file.

| File | Rows | Columns |
|------|------|---------|
| `store_orders.csv` | 6,031 | `order_id`, `order_date`, `customer_id`, `city`, `category`, `product`, `channel`, `payment_method`, `status`, `quantity`, `price`, `discount`, `amount` |

Cleaning removes 40 duplicate orders and 15 rows where the
amount does not match `quantity * price - discount`, fixes city
spelling (`mumbai`, `MUMBAI`, ` Pune ` all become one city), and
fills missing city/channel as `Unknown`. That leaves 5,976 clean
orders. Only `Delivered` orders count as revenue.

## Questions and answers

| # | Question | Answer |
|---|----------|--------|
| Q1 | Total delivered orders, revenue and average order? | **5,270 delivered orders, revenue Rs. 1,71,51,426, average order Rs. 3,254.54** |
| Q2 | Which category brings the money? | **Electronics Rs. 1,23,41,679 (71.96%), Fashion 13.44%, Home 8.47%, Grocery 4.92%, Beauty 1.22%** |
| Q3 | How did revenue move month by month? | **Best month November Rs. 22,72,751; weakest June Rs. 9,03,196 - November is 2.52x June** |
| Q4 | Which city brings the money? | **Mumbai Rs. 39,51,718 (23.04%), Delhi 17.43%, Bengaluru 14.07%, Pune 13.83%** |
| Q5 | Which category gets returned most? | **Beauty 13.37% and Fashion 11.66% returned, Grocery only 1.54%** |
| Q6 | Top products and repeat customers? | **Smartphone alone Rs. 79,66,849 (46.45% of all revenue); 1,343 of 1,540 customers (87.21%) ordered more than once** |

## What I found

- **This store is really a phone store.** Electronics is 71.96%
  of revenue and one product, Smartphone, is 46.45% of all
  money. If phone prices or supply change, the whole business
  shakes. Growing Fashion and Home is not extra work, it is
  safety.
- **The year is decided in 3 months.** October to December give
  37.23% of the full year's revenue, and November alone is
  2.52x June. Stock, staff and ads must be ready before
  October; June needs a sale or a new launch, not the same
  plan as November.
- **Returns eat Fashion and Beauty.** 13.37% of Beauty and
  11.66% of Fashion orders come back, against 1.54% for
  Grocery. Better size charts, real photos and shade guides
  would save more money than more ads for these categories.
- **Two cities carry the store.** Mumbai (23.04%) and Delhi
  (17.43%) together are 40.47% of revenue. Delivery speed and
  service in these two cities matter most, and Jaipur (5.49%)
  and Ahmedabad (5.55%) are where growth can come from.
- **Customers come back, but orders are small.** 87.21% of
  customers ordered more than once, so trust is there. But the
  median order is only Rs. 1,299 and 40.40% of orders are
  under Rs. 1,000, while the average is Rs. 3,254.54 because
  phones pull it up. Bundles and free delivery above Rs. 999
  can lift the small orders.

![Monthly revenue](chart1.svg)

*Delivered revenue by month: flat most of the year, a June dip,
then a big October-November festive jump - the year is not even.*

![Revenue by category](chart2.svg)

*Delivered revenue by category: Electronics is more than the
other four categories put together - the store depends on it.*

![Order value spread](chart3.svg)

*How big a typical order is: most orders are small (under
Rs. 2,000) with a long tail of big phone orders - that is why
the median (Rs. 1,299) is far below the average (Rs. 3,254.54).*

![Revenue by city](chart4.svg)

*Delivered revenue by city: Mumbai first, Delhi second, then a
gap - two cities give 40.47% of all revenue.*

## What I learned

The full flow is: clean first, then answer, then chart. The
cleaning step mattered - 40 duplicates and 15 wrong amounts
would have quietly changed every total. In SQL, fixing city
spelling needed a small trick because SQLite has no title-case
function: `UPPER` on the first letter plus `LOWER` on the rest.
Python and SQL answers matched exactly on all 6 questions.

30 days done. The series started with a 20-row sales file and
ends with 6,031 orders, cleaning, a SQL view, and four charts -
same questions in Python and SQL, every single day.

**Tools:** Python (pandas) + SQL (SQLite), answers matched.
