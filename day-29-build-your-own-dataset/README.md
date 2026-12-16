# Day 29 - Build Your Own Dataset

Can I design a realistic dataset myself, so that the patterns in
the data come from my own business choices - and then check if
the analysis finds those patterns back?

## Dataset

`data/tiffin_orders.csv` - orders of an Indian tiffin (home-food)
service, Jan-Jun 2026. This dataset is synthetic practice data
that I designed and made myself with `make_dataset.py` (seed 29,
so the same file is made every run):

| File | Rows | Columns |
|------|------|---------|
| `tiffin_orders.csv` | 1,922 | `order_id`, `order_date`, `customer_id`, `city`, `plan_type`, `meal_type`, `channel`, `payment_method`, `status`, `quantity`, `price_per_meal`, `discount`, `amount` |

### Why I designed it this way

- **Weekdays bigger than weekends.** Tiffin is mostly for office
  and college people, so weekday orders are about 1.4x the base
  and weekend orders about 0.55x.
- **Lunch bigger than dinner** (55% / 30% / 15% for Lunch /
  Dinner / Both), for the same office reason.
- **Meal mix like India:** Veg 62%, Non-Veg 28%, Jain 10%.
  Non-Veg costs Rs. 40 extra, Jain Rs. 10 extra. Lunch is
  Rs. 120, dinner Rs. 130, both Rs. 220.
- **City mix:** Mumbai 38%, Pune 27%, Bengaluru 20%, Delhi 15%.
- **Payment mix:** UPI 68%, Cash 22%, Card 10%, because that is
  how small Indian businesses mostly get paid now.
- **Slow growth:** base orders rise from about 7 a day in January
  to about 12 a day in June, like a new business growing.
- **About 8% cancellations,** and small discounts (Rs. 10-30) on
  about 30% of orders.
- **Dirty rows on purpose,** like a real file: 20 duplicate
  orders, 15 rows with missing city, 12 with missing channel,
  10 with a wrong amount, and 40 with messy city spelling
  (`mumbai`, `MUMBAI`, ` Pune `).

Cleaning removes the 20 duplicates and 9 bad-amount rows, fixes
city spelling, and fills missing city/channel as `Unknown`.
That leaves 1,893 clean orders. Only `Delivered` orders count
as revenue.

## Questions and answers

| # | Question | Answer |
|---|----------|--------|
| Q1 | Total delivered orders, revenue and average order? | **1,740 delivered orders, revenue Rs. 3,17,250, average order Rs. 182.33** |
| Q2 | Which city brings the money? | **Mumbai Rs. 1,20,920 (38.12%), Pune Rs. 82,050 (25.86%), Bengaluru Rs. 63,870 (20.13%), Delhi Rs. 47,410 (14.94%)** |
| Q3 | Which meal type sells most? | **Veg 1,100 orders (63.22%, Rs. 1,82,530), Non-Veg 454 (26.09%, Rs. 1,02,110), Jain 186 (10.69%, Rs. 32,610)** |
| Q4 | Weekday vs weekend? | **Weekday 1,523 orders (87.53%, Rs. 2,77,200), Weekend 217 orders (12.47%, Rs. 40,050)** |
| Q5 | Which channel cancels most? | **Walk-in 9.12% and App 9.05% cancelled, WhatsApp only 6.65%** |
| Q6 | Is it growing month by month? | **Jan Rs. 40,050 to May Rs. 64,920, but June fell 5.27% to Rs. 61,500 even with the most orders (350)** |

Design check: lunch is 55.57% of clean orders (planned 55%) and
UPI is 68.89% (planned 68%), so the planned patterns are there.

## What I found

- This is a weekday business. Weekdays give 87.53% of orders -
  about 11.81 orders per weekday against 4.17 per weekend day,
  almost 3 times more. Kitchen staff and delivery should be
  planned for weekdays, and weekends need a special offer or
  fewer staff, not the same setup.
- Veg brings the volume, Non-Veg brings the value. Veg is
  63.22% of orders, but a Non-Veg order is worth Rs. 224.91 on
  average against Rs. 165.94 for Veg. Losing veg customers
  hurts order count, losing non-veg customers hurts revenue
  faster - both need different care.
- June is a warning: orders were the highest of all 6 months
  (350), but revenue fell 5.27% from May because the average
  order dropped from Rs. 189.27 to Rs. 175.71. More orders does
  not always mean more money - the mix of plans and discounts
  matters. Mumbai is also 38.12% of revenue, so one city
  problem would hurt the whole business.

![Monthly revenue](chart.svg)

*Delivered revenue by month (Rs. lakh): revenue grows from
January to May, then June dips even though June has the most
orders - order count and revenue can move in opposite ways.*

## What I learned

When I design data with weights like "Veg 62%", the final data
comes close but not exact - Veg came to 63.22%, UPI to 68.89%,
lunch to 55.57%. Random choice never gives the exact planned
number. The June dip also came from randomness: I designed
growth every month, but June got cheaper orders by chance, so
revenue fell. That is a good lesson - in real data also, first
check average order value and mix before saying growth stopped.
Python and SQL answers matched exactly.

**Tools:** Python (pandas) + SQL (SQLite), answers matched.
