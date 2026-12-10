# Day 23 — 4-table JOIN: How Much Money Did We Actually Collect?

My shop takes orders, but the order table, the customer table, the
product table and the payment table all live separately — so when I
join all four together, how much money did we actually collect,
which payment method and which category brings it in, and how much
is stuck in unpaid or half-paid orders?

## Dataset

`data/` — four tables of an Indian general store, Jan–Nov 2026
(synthetic practice data, generated with Python, seed 23):

| File | Rows | Columns |
|------|------|---------|
| `customers.csv` | 400 | `customer_id`, `name`, `city`, `signup_date` |
| `products.csv` | 60 | `product_id`, `product_name`, `category`, `price` |
| `orders.csv` | 1,500 | `order_id`, `customer_id`, `product_id`, `order_date`, `quantity` |
| `payments.csv` | 1,505 | `payment_id`, `order_id`, `payment_method`, `paid_amount`, `payment_date` |

The mess was put in on purpose: 12 orders have no customer, 8
orders point at product P999 which does not exist, 20 orders have
no payment at all, 10 orders were paid in two parts, and 15 payments
point at orders O9001–O9015 which do not exist. A payment row with
amount 0 is a failed payment — it counts as a payment row, but as
Rs. 0 collected.

## Questions & results

| # | Question | Answer |
|---|----------|--------|
| Q1 | Overview | **400 customers, 60 products, 1,500 orders, 1,505 payments; 1,488 orders have a customer, 1,492 have a known product, 1,480 have a payment; 20 orders have no payment; 15 orphan payments (no order); 12 orders have no customer, 8 have an unknown product** |
| Q2 | Billed vs collected, by payment method | **UPI: billed Rs. 27,48,112.22, paid Rs. 26,41,534.62 (96.12%). Card: Rs. 13,38,580.89 / Rs. 12,93,061.27 (96.60%). COD: Rs. 9,66,975.21 / Rs. 9,19,158.74 (95.06%). Wallet: Rs. 7,32,292.42 / Rs. 6,80,799.00 (92.97%). NetBanking: Rs. 3,91,642.66 / Rs. 3,82,733.40 (97.73%)** |
| Q3 | Top categories & cities by paid revenue | **Electronics Rs. 17,70,533.70, Home & Kitchen Rs. 13,20,884.04, Footwear Rs. 12,53,451.30; Mumbai Rs. 14,97,121.67, Pune Rs. 13,54,651.98** |
| Q4 | Money stuck | **20 orders with no payment worth Rs. 77,455.00; 141 partial orders, shortfall Rs. 1,65,618.74; 34 overpaid orders, excess Rs. 11,716.85; 30 orders with a payment row but Rs. 0 received (billed Rs. 1,21,082.27)** |
| Q5 | Customers | **Top customer Karan Das (C0124, Nashik) paid Rs. 69,404.17; 10 customers never ordered; 0 customers ordered but paid nothing** |
| Q6 | Payment timing | **COD fastest at 1.50 days; UPI 4.97, Card 5.07, Wallet 5.23, NetBanking 5.02 days; 12.89% paid same day, 62.42% within 7 days, 24.70% after 7 days (of 1,490 matched payments)** |

Overall: we billed **Rs. 62,55,058.40** on the 1,492 orders with a
known product (average order value Rs. 4,192.40) and collected
**Rs. 59,02,619.24** on those orders — **94.37%**. The gap is
**Rs. 3,52,439.16**, and it adds up exactly: Rs. 77,455.00 unpaid +
Rs. 1,65,618.74 partial shortfall + Rs. 1,21,082.27 failed payments −
Rs. 11,716.85 overpaid. On top of that, the 15 orphan payments
brought in **Rs. 14,667.79** that cannot be matched to any order.

### Billed vs collected, by payment method

| Method | Payments | Billed | Paid | Collection |
|--------|----------|--------|------|------------|
| UPI | 667 | Rs. 27,48,112.22 | Rs. 26,41,534.62 | 96.12% |
| Card | 309 | Rs. 13,38,580.89 | Rs. 12,93,061.27 | 96.60% |
| COD | 240 | Rs. 9,66,975.21 | Rs. 9,19,158.74 | 95.06% |
| Wallet | 175 | Rs. 7,32,292.42 | Rs. 6,80,799.00 | 92.97% |
| NetBanking | 114 | Rs. 3,91,642.66 | Rs. 3,82,733.40 | 97.73% |

### Top 5 categories and cities by paid revenue

| Category | Paid | City | Paid |
|----------|------|------|------|
| Electronics | Rs. 17,70,533.70 | Mumbai | Rs. 14,97,121.67 |
| Home & Kitchen | Rs. 13,20,884.04 | Pune | Rs. 13,54,651.98 |
| Footwear | Rs. 12,53,451.30 | Nashik | Rs. 5,26,066.42 |
| Clothing | Rs. 7,84,073.47 | Thane | Rs. 4,38,450.18 |
| Beauty | Rs. 3,91,120.23 | Nagpur | Rs. 4,11,557.08 |

(Grocery is 6th, Rs. 3,82,556.50.)

### Top 5 customers by paid revenue

| Customer | City | Paid |
|----------|------|------|
| Karan Das (C0124) | Nashik | Rs. 69,404.17 |
| Kabir Shinde (C0145) | Pune | Rs. 61,752.19 |
| Ananya Chopra (C0343) | Pune | Rs. 61,105.61 |
| Aadhya Reddy (C0176) | Pune | Rs. 51,086.44 |
| Priya Reddy (C0320) | Pune | Rs. 47,866.60 |

## What I found

- We collected 94.37% of what we billed, but Rs. 3,52,439.16 is still stuck — and it is not one problem, it is three: 20 orders with no payment at all (Rs. 77,455.00), 141 half-paid orders (shortfall Rs. 1,65,618.74) and 30 orders whose payment failed completely (billed Rs. 1,21,082.27, received Rs. 0). The 20 no-payment orders are the easiest to chase first — they have no payment row at all, so nobody has even tried to collect them.
- Wallet is the leakiest method (92.97% collected, the lowest of the five) while NetBanking is the tightest (97.73%) — but UPI is where the money is: 667 payments, Rs. 26,41,534.62 collected. And money is slow: only 12.89% of payments arrive the same day and 24.70% take more than a week, except COD, which averages 1.50 days because the cash comes with the delivery.
- Two cities carry the shop: Mumbai + Pune together paid Rs. 28,51,773.65, nearly half of everything collected, and Electronics alone paid Rs. 17,70,533.70. But 10 customers never ordered at all, and 15 payments worth Rs. 14,667.79 cannot be matched to any order — that money is in the bank but invisible in every order report, so the shop needs a rule that a payment cannot be recorded without a real order_id.

## Chart

![Billed vs collected, by payment method](chart.svg)

*Grouped bar chart: billed vs collected (Rs. lakh) for each payment method. What matters: UPI is the biggest bar by far, and Wallet has the widest gap between billed and collected — billed Rs. 7.32 lakh but only Rs. 6.81 lakh came in.*

## Python vs SQL approach

| Step | Python (pandas) | SQL (SQLite) |
|------|-----------------|--------------|
| One row per order | `merge` orders → customers → products, then `groupby` payments per order | one `joined` view: `LEFT JOIN` customers, products, and a `pay_agg` CTE (payments grouped per order) |
| Billed value | `quantity * price`, `round(... * 100)` to integer paise | `CAST(ROUND(quantity * price * 100) AS INTEGER)`, `NULL` when the product is unknown |
| Paid per order | `groupby("order_id").sum()` of payments | `SUM(CAST(ROUND(paid_amount * 100) AS INTEGER))` inside `pay_agg` |
| Order's method | first payment row's method (split payments share one method) | `MIN(payment_method)` in `pay_agg` — split payments share one method, so the billed value is never counted twice |
| Days to pay | `(payment_date - order_date).dt.days` on the inner-joined payments | `CAST(julianday(payment_date) - julianday(order_date) AS INTEGER)` |
| Top-N ties | sort by value desc, then name/id asc | `ORDER BY paid_paise DESC, <name/id> ASC` |
| Orphan payments | `~pay.order_id.isin(orders.order_id)` | `NOT EXISTS (SELECT 1 FROM orders_raw ...)` |

## What I learned

- An INNER JOIN would have silently dropped the 12 no-customer orders, the 8 unknown-product orders and the 20 unpaid orders — exactly the rows the business question is about. With 4 tables, the join type IS the analysis: LEFT JOIN keeps the dirty rows visible so they can be counted instead of vanishing.
- Counting money in paise (integers) in both scripts made every number agree to the paisa — `quantity * price` in rupees leaves float dust, and rounding once to integer paise kills it. The one number that needed care was the gap: billed minus paid only adds up once you remember the overpaid orders push the other way (Rs. 11,716.85 excess).
- One order paid in two parts must still count its billed value once. I gave both parts of a split payment the same method and took MIN(method) per order in SQL, so the billed value is never double-counted — grouping the payment rows directly would have counted it twice.

## Tools

Python (pandas) + SQL (SQLite), answers matched.
