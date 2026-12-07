# Day 20 — Percentile and Top-N per Group: Which Products Carry Each Category, and Where Do Salaries Really Sit?

My electronics store sells 60 products in 6 categories, and I employ
1,050 people in 8 departments. I wanted two answers: which products
actually carry each category — the top 3 — and where salaries really
sit: what does a 90th-percentile salary look like, and who are the top
10% earners? Percentiles and top-N per group answer both with the same
tool: rank everything, then cut the ranking.

## Dataset

`data/product_sales.csv` — 1,258 rows, 7 columns (`sale_id`,
`product_name`, `category`, `city`, `units`, `unit_price`,
`sale_date`). Sales of an Indian electronics store, Jan–Nov 2026,
60 products, 6 categories, 10 cities. `data/employees.csv` —
1,083 rows, 6 columns (`employee_id`, `name`, `department`, `city`,
`salary`, `joining_date`) — 1,050 employees in 8 departments.
Synthetic practice data (generated with Python, seed 20) — no real
store's data, so it is labelled honestly as synthetic.

Both files are slightly dirty on purpose. The sales file has 20
duplicate `sale_id` rows, 15 rows with a missing unit price, 10 rows
with a missing unit count, 8 rows with units of 0 or less, and 5 rows
with a missing sale date. The employees file has 12 duplicate
`employee_id` rows, 10 rows with a missing salary, 5 rows with a
salary of 0 or less, and 6 rows with a missing department. Both
scripts clean them the same way — drop missing values, drop zero or
negative amounts, dedupe on the id — and after cleaning there are
**1,200 sale rows** and **1,050 employees**.

## Questions & results

| # | Question | Answer |
|---|----------|--------|
| Q1 | Overview | **1,200 clean sale rows, 60 products in 6 categories, total revenue Rs. 9,85,91,366; 1,050 clean employees in 8 departments, total monthly salary bill Rs. 6,82,34,500** |
| Q2 | Top 3 products per category | **18 products.** Best-selling product overall is **HP Victus Gaming (Laptops, Rs. 1,00,71,345)**. The top 3 of every category together bring **Rs. 4,91,34,746 — 49.84% of all revenue** |
| Q3 | Salary percentiles | P10 **Rs. 34,300**, P25 **Rs. 44,100**, P50 (median) **Rs. 58,300**, P75 **Rs. 78,100**, P90 **Rs. 1,02,600** |
| Q4 | Top 10% earners | **106 employees** earn Rs. 1,02,600 or more (the P90 salary). Together they take **Rs. 1,40,33,500 — 20.57% of the whole salary bill**. Most of them sit in **Engineering (65 of them)** |
| Q5 | Products above their category's 75th percentile | **12 of 60 products** earn more than their category's P75 product. Together they bring **Rs. 3,60,89,271 — 36.60% of all revenue** |
| Q6 | Salary percentiles by department | Highest median salary is **Engineering (Rs. 99,700)**, lowest is **Support (Rs. 41,400)**. Widest pay gap (P90 minus P10) is in **Engineering (Rs. 87,900)** |

### Top 3 products in each category

| Category | #1 | #2 | #3 |
|----------|----|----|----|
| Beauty | Forest Essentials Serum (Rs. 1,13,068) | Nivea Body Lotion (Rs. 73,044) | Sugar Matte Lipstick (Rs. 72,380) |
| Fashion | Allen Solly Blazer (Rs. 6,13,360) | Nike Running Shoes (Rs. 4,54,447) | Adidas Sneakers (Rs. 3,86,271) |
| Home Appliances | LG 260L Fridge (Rs. 31,56,789) | Samsung 7kg Washing Machine (Rs. 24,00,084) | Voltas 1.5T AC (Rs. 23,59,455) |
| Kitchen | Sunflame Chimney (Rs. 4,94,278) | Pigeon Gas Stove 4 Burner (Rs. 3,67,212) | Butterfly Wet Grinder (Rs. 3,07,355) |
| Laptops | HP Victus Gaming (Rs. 1,00,71,345) | MacBook Air M3 (Rs. 87,84,588) | Acer Aspire Lite (Rs. 73,03,316) |
| Mobiles | iPhone 15 (Rs. 65,16,903) | POCO X6 (Rs. 30,44,153) | OnePlus Nord CE 4 (Rs. 26,16,698) |

## What I found

- The top 3 products carry half the business: just 18 of 60 products bring 49.84% of all revenue, and one laptop — HP Victus Gaming at Rs. 1,00,71,345 — is worth more than the whole Beauty top 3 put together. If any of these 18 go out of stock, half the revenue is at risk, so they are the ones to protect first.
- Pay is very uneven, and it is concentrated in one department: the top 10% (106 people) take 20.57% of the whole salary bill, and 65 of those 106 sit in Engineering. The median Engineering salary (Rs. 99,700) is more than double the median Support salary (Rs. 41,400) — that gap is the first thing to look at before the next salary review.
- The top quartile is small and valuable: only 12 products sit above their category's 75th percentile, yet they bring 36.60% of revenue. With 10 products in each category, the top 3 per category and the top quartile are nearly the same set — two ways of cutting one ranking, and both point at the same few winners.

## Chart

![Top 3 products in each category by revenue](chart.svg)

*Horizontal bar chart: the top 3 products in each of the 6 categories, revenue in Rs. lakh, one colour per category. What matters: Laptops tower over everything else — the top 3 laptops alone are worth more than the top 3 of Beauty, Fashion and Kitchen combined.*

## Python vs SQL approach

| Step | Python (pandas) | SQL (SQLite) |
|------|-----------------|--------------|
| Clean the sales | `dropna` on date/units/price, `units > 0`, `unit_price > 0`, `drop_duplicates("sale_id")` | `WHERE sale_date IS NOT NULL AND units IS NOT NULL AND unit_price IS NOT NULL AND units > 0 AND unit_price > 0` + `ROW_NUMBER() OVER (PARTITION BY sale_id ORDER BY rowid)` |
| Clean the employees | `dropna` on department/salary, `salary > 0`, `drop_duplicates("employee_id")` | same `WHERE` rules + `ROW_NUMBER() OVER (PARTITION BY employee_id ORDER BY rowid)` |
| Product revenue | `groupby(["category", "product_name"])["revenue"].sum()` | `GROUP BY category, product_name`, `SUM(revenue)` |
| Top-N per group | `groupby("category")["revenue"].rank(method="first", ascending=False)` | `ROW_NUMBER() OVER (PARTITION BY category ORDER BY revenue DESC, product_name ASC)` |
| Percentile | nearest-rank in Python: `sorted[v][(p*n + 99)//100 - 1]` | nearest-rank in SQL: `ROW_NUMBER() OVER (ORDER BY salary)` and pick `rn = (p*n + 99)/100` |
| Top 10% earners | `salary >= P90` | `salary >= (SELECT salary FROM emp_ranked WHERE rn = (90*n + 99)/100)` |
| P75 threshold per category | `pct_rank` on each category's product revenues | `ROW_NUMBER() OVER (PARTITION BY category ORDER BY revenue)` and pick `rn_asc = (75*n_cat + 99)/100` |

## What I learned

- SQLite has no PERCENTILE function at all, so I had to build percentiles myself with ROW_NUMBER and a rank formula. I used nearest-rank — rank = (p × n + 99) // 100 — because the same integer formula runs in Python and in SQL, so the two answers cannot drift apart the way two different quantile methods would.
- The top 10% is not exactly 10% of people: 106 employees earn the P90 salary or more, not 105, because several people earn exactly Rs. 1,02,600. A percentile is a value in the data, not a clean cut — ties at the boundary always push the count over.
- Top-N and percentiles are the same idea twice: with 10 products in each category, the top 3 per category and the products above the 75th percentile are almost the same list. Once you can rank inside a group, both questions are one query apart.

## Tools

Python (pandas) + SQL (SQLite), answers matched.
