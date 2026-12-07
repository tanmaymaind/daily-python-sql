"""Day 20 — Percentile and Top-N per Group (Python / pandas).

Business question: my electronics store sells 60 products in 6
categories, and I employ 1,050 people in 8 departments. Which products
actually carry each category — the top 3 — and where do salaries
really sit: what does a 90th-percentile salary look like, and who are
the top 10% earners? Percentiles and top-N per group answer both with
the same tool: rank everything, then cut the ranking.

Dataset: data/product_sales.csv (1,258 rows, 7 columns) — sales of an
Indian electronics store, Jan–Nov 2026, 60 products, 6 categories,
10 cities; data/employees.csv (1,083 rows, 6 columns) — 1,050
employees in 8 departments. Synthetic practice data (generated with
Python, seed 20) — no real store's data, so it is labelled honestly
as synthetic.

Cleaning (identical in both scripts):
  product_sales:
    1. drop rows with a missing sale_date, units or unit_price,
    2. drop rows with units <= 0 or unit_price <= 0 (wrong entries),
    3. drop duplicate sale_id values (keep the first row loaded);
    revenue = units * unit_price (whole rupees, no rounding).
  employees:
    1. drop rows with a missing department or salary,
    2. drop rows with salary <= 0,
    3. drop duplicate employee_id values (keep the first row loaded).

Percentiles use the nearest-rank method, the same in both scripts:
rank = (p * n + 99) // 100 (1-based), value = the rank-th smallest
value. So P90 of 1,050 salaries is the 945th smallest salary. The
same integer formula runs in SQL, which is why the two scripts agree
exactly — no floating-point quantile method to disagree about.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

CATEGORIES = ["Beauty", "Fashion", "Home Appliances", "Kitchen",
              "Laptops", "Mobiles"]
CAT_COLORS = {"Mobiles": "#1f5fa8", "Laptops": "#2e8b57",
              "Home Appliances": "#d97706", "Kitchen": "#7c3aed",
              "Fashion": "#be185d", "Beauty": "#0e7490"}


def inr(n):
    """Format an integer in Indian digit grouping: 1011004 -> 10,11,004."""
    s = str(int(round(n)))
    if len(s) <= 3:
        return s
    tail, head = s[-3:], s[:-3]
    parts = []
    while len(head) > 2:
        parts.append(head[-2:])
        head = head[:-2]
    parts.append(head)
    return ",".join(reversed(parts)) + "," + tail


def money(n):
    return "Rs. " + inr(n)


def pct_rank(values, p):
    """Nearest-rank percentile: rank = (p*n + 99)//100 (1-based)."""
    s = sorted(values)
    n = len(s)
    rank = (p * n + 99) // 100
    return s[rank - 1]


# ---------------------------------------------------------------- load + clean
raw_sales = pd.read_csv("data/product_sales.csv")
sales = raw_sales.dropna(subset=["sale_date", "units", "unit_price"])
sales = sales[(sales["units"] > 0) & (sales["unit_price"] > 0)]
sales = sales.drop_duplicates(subset=["sale_id"], keep="first").copy()
sales["units"] = sales["units"].astype(int)
sales["unit_price"] = sales["unit_price"].astype(int)
sales["revenue"] = sales["units"] * sales["unit_price"]

raw_emp = pd.read_csv("data/employees.csv")
emp = raw_emp.dropna(subset=["department", "salary"])
emp = emp[emp["salary"] > 0]
emp = emp.drop_duplicates(subset=["employee_id"], keep="first").copy()
emp["salary"] = emp["salary"].astype(int)

# ------------------------------------------- product revenue, ranked per group
prod = (sales.groupby(["category", "product_name"], as_index=False)
        ["revenue"].sum())
prod = prod.sort_values(["category", "revenue", "product_name"],
                        ascending=[True, False, True]).reset_index(drop=True)
prod["rank"] = prod.groupby("category")["revenue"].rank(
    method="first", ascending=False).astype(int)
top3 = prod[prod["rank"] <= 3].copy()

# ------------------------------------------------- per-category P75 of products
p75 = {}
for cat, g in prod.groupby("category"):
    p75[cat] = pct_rank(g["revenue"].tolist(), 75)
prod["p75"] = prod["category"].map(p75)
above_p75 = prod[prod["revenue"] > prod["p75"]].copy()

# ---------------------------------------------------------------- Q1 overview
total_rev = int(sales["revenue"].sum())
n_products = int(prod["product_name"].nunique())
n_cats = int(prod["category"].nunique())
n_emp = len(emp)
total_salary = int(emp["salary"].sum())

# ------------------------------------------- Q2 top 3 products per category
best = prod.sort_values(["revenue", "product_name"],
                        ascending=[False, True]).iloc[0]
top3_rev = int(top3["revenue"].sum())
top3_share = round(100.0 * top3_rev / total_rev, 2)

# ------------------------------------------- Q3 salary percentiles (overall)
salaries = emp["salary"].tolist()
p10, p25, p50, p75_sal, p90 = (pct_rank(salaries, p)
                               for p in (10, 25, 50, 75, 90))

# ------------------------------------------------- Q4 top 10% earners
top_earners = emp[emp["salary"] >= p90].copy()
n_top = len(top_earners)
top_sal = int(top_earners["salary"].sum())
top_share = round(100.0 * top_sal / total_salary, 2)
top_dept_counts = (top_earners.groupby("department").size()
                   .reset_index(name="n")
                   .sort_values(["n", "department"],
                                ascending=[False, True]))
top_dept = top_dept_counts.iloc[0]["department"]
top_dept_n = int(top_dept_counts.iloc[0]["n"])

# ---------------------------------- Q5 products above their category's P75
n_above = len(above_p75)
above_rev = int(above_p75["revenue"].sum())
above_share = round(100.0 * above_rev / total_rev, 2)

# ------------------------------- Q6 salary percentiles by department
dept_rows = []
for dept, g in emp.groupby("department"):
    s = g["salary"].tolist()
    d10 = pct_rank(s, 10)
    d50 = pct_rank(s, 50)
    d90 = pct_rank(s, 90)
    dept_rows.append({"department": dept, "n": len(s), "p10": d10,
                      "p50": d50, "p90": d90, "gap": d90 - d10})
dept_df = pd.DataFrame(dept_rows)
hi_med = dept_df.sort_values(["p50", "department"],
                             ascending=[False, True]).iloc[0]
lo_med = dept_df.sort_values(["p50", "department"],
                             ascending=[True, True]).iloc[0]
wide = dept_df.sort_values(["gap", "department"],
                           ascending=[False, True]).iloc[0]

# -------------------------------------------------------------------- print
print("Q1  Overview: %d clean sale rows, %d products in %d categories, "
      "total revenue %s; %d clean employees in %d departments, total "
      "monthly salary bill %s"
      % (len(sales), n_products, n_cats, money(total_rev), n_emp,
         emp["department"].nunique(), money(total_salary)))
print("Q2  Top 3 per category: %d products. Best-selling product "
      "overall is %s (%s, %s). The top 3 of every category together "
      "bring %s — %.2f%% of all revenue"
      % (len(top3), best["product_name"], best["category"],
         money(int(best["revenue"])), money(top3_rev), top3_share))
print("Q3  Salary percentiles (nearest-rank, %d employees): P10 %s, "
      "P25 %s, P50 (median) %s, P75 %s, P90 %s"
      % (n_emp, money(p10), money(p25), money(p50), money(p75_sal),
         money(p90)))
print("Q4  Top 10%% earners: %d employees earn %s or more (the P90 "
      "salary). Together they take %s — %.2f%% of the whole salary "
      "bill. Most of them sit in %s (%d of them)"
      % (n_top, money(p90), money(top_sal), top_share, top_dept,
         top_dept_n))
print("Q5  Products above their category's 75th percentile: %d of %d "
      "products earn more than their category's P75 product. Together "
      "they bring %s — %.2f%% of all revenue"
      % (n_above, n_products, money(above_rev), above_share))
print("Q6  Salary percentiles by department: highest median salary is "
      "%s (%s), lowest is %s (%s). Widest pay gap (P90 minus P10) is "
      "in %s (%s)"
      % (hi_med["department"], money(int(hi_med["p50"])),
         lo_med["department"], money(int(lo_med["p50"])),
         wide["department"], money(int(wide["gap"]))))

# Top-3 table, printed so the SQL run can be diffed against it.
print("TOP3 TABLE")
for _, r in top3.sort_values(["category", "rank"]).iterrows():
    print("%s | %s | %s" % (r["category"], r["product_name"],
                            inr(int(r["revenue"]))))

# --------------------------------------------------------------------- chart
top3_sorted = top3.sort_values(["category", "rank"])
labels = ["%s (%s)" % (r["product_name"], r["category"])
          for _, r in top3_sorted.iterrows()]
values = [int(r["revenue"]) / 100000.0 for _, r in top3_sorted.iterrows()]
colors = [CAT_COLORS[r["category"]] for _, r in top3_sorted.iterrows()]

fig, ax = plt.subplots(figsize=(11, 7.2))
y = range(len(labels))
ax.barh(list(y), values, color=colors, height=0.62)
ax.set_yticks(list(y))
ax.set_yticklabels(labels, fontsize=9)
ax.invert_yaxis()
ax.set_xlabel("Revenue (Rs. lakh)")
ax.set_title("Top 3 products in each category by revenue — Jan–Nov 2026",
             fontsize=13)
for yi, v in zip(y, values):
    ax.text(v + 0.25, yi, "%.1f" % v, va="center", fontsize=8.5)
ax.set_xlim(0, max(values) * 1.18)
ax.grid(axis="x", alpha=0.3)
fig.tight_layout()
fig.savefig("chart.svg", format="svg")
print("Chart saved to chart.svg")
