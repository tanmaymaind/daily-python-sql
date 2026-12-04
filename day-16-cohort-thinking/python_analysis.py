"""Day 16 — Cohort Thinking: an online grocery store (Python / pandas).

Business question: an Indian online grocery store gets new customers
every month — but do they ever come back? A customer's cohort is the
month of their first order. This exercise groups customers by cohort
and asks: how many came back, how fast, and which first purchase
brings people back?

Dataset: data/orders.csv (1,555 rows, 6 columns), an Indian online
grocery store's orders, Jan-Nov 2026, 1,000 customers, 5 categories
(Groceries, Fruits & Vegetables, Snacks & Beverages, Personal Care,
Home Essentials) and 10 cities (synthetic practice data, seed 16).
Same 6 business questions as queries.sql — answers must match the
SQL run.

Cleaning (identical in both scripts):
  1. drop rows with a missing amount,
  2. drop rows with amount <= 0 (wrong entries),
  3. drop duplicate order_id values (keep the first row loaded).
Rows with a missing city are KEPT — the city is not needed here.
Note: a customer's later orders are capped at 2026-11-30, so the
newest cohorts (Oct-Nov) had almost no time to repeat yet — a real
cohort effect, not a data error. Q5 only compares mature cohorts
(Jan-Aug, 3+ months to repeat).
"""
import statistics
from decimal import Decimal, ROUND_HALF_UP

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def inr(x):
    return f"Rs. {x:,}"


def pct2(num, den):
    """Percentage to 2 decimals, half-up from exact integers."""
    return float((Decimal(int(num)) * 100 / Decimal(int(den))
                  ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def avg2(total, n):
    """Mean to 2 decimals, half-up from exact integers."""
    return float((Decimal(int(total)) / Decimal(int(n))
                  ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


df = pd.read_csv("data/orders.csv", parse_dates=["order_date"])
raw_rows = len(df)
df = df.dropna(subset=["amount"])
df = df[df["amount"] > 0]
df = df.drop_duplicates(subset=["order_id"], keep="first")
df["amount"] = df["amount"].astype(int)
# stable sort: within one customer, earliest date first; ties keep
# the CSV order, exactly like SQL's ORDER BY order_date, rowid.
df = df.sort_values(["customer_id", "order_date"], kind="stable")
df["rn"] = df.groupby("customer_id").cumcount() + 1
df["cohort"] = df.groupby("customer_id")["order_date"].transform("min")
df["cohort"] = df["cohort"].dt.strftime("%Y-%m")
print(f"Raw rows: {raw_rows}, clean orders: {len(df)}, "
      f"total revenue: {inr(df['amount'].sum())}")
print()

# per-customer summary: orders, first date, second date, first category
cust = df.groupby("customer_id").agg(
    orders=("order_id", "count"),
    first_date=("order_date", "min"),
    first_category=("category", "first"),
)
second = df[df["rn"] == 2][["customer_id", "order_date"]].rename(
    columns={"order_date": "second_date"})
cust = cust.join(second.set_index("customer_id"))
cust["came_back"] = cust["orders"] >= 2
cust["days_to_second"] = (cust["second_date"] - cust["first_date"]).dt.days
cust["cohort"] = cust["first_date"].dt.strftime("%Y-%m")
n_customers = len(cust)
n_repeat = int(cust["came_back"].sum())
n_one = n_customers - n_repeat

# ---- Q1: how many came back? ------------------------------------------------
print("Q1 — How many customers came back?")
print(f"Customers: {n_customers}, one-and-done: {n_one}, "
      f"came back (2+ orders): {n_repeat}")
print(f"Repeat rate: {pct2(n_repeat, n_customers)}%")
print(f"Total orders: {len(df)}, total revenue: {inr(df['amount'].sum())}, "
      f"avg orders per customer: {avg2(len(df), n_customers)}")
print()

# ---- Q2: repeat rate by cohort month -----------------------------------------
print("Q2 — Repeat rate by first-order month (cohort)")
cohort = cust.groupby("cohort").agg(
    customers=("orders", "count"),
    repeaters=("came_back", "sum"))
cohort["repeat_rate"] = [
    pct2(r, c) for r, c in zip(cohort["repeaters"], cohort["customers"])]
print(cohort.to_string())
print()

# ---- Q3: how fast do they come back? -----------------------------------------
gaps = cust.loc[cust["came_back"], "days_to_second"]
median_days = statistics.median(gaps)
print("Q3 — Days from first order to second order (repeaters only)")
print(f"Repeaters: {len(gaps)}, median: {median_days} days, "
      f"fastest: {int(gaps.min())} days, slowest: {int(gaps.max())} days")
print()

# ---- Q4: first-order revenue vs repeat-order revenue -------------------------
first_rev = int(df[df["rn"] == 1]["amount"].sum())
repeat_rev = int(df[df["rn"] > 1]["amount"].sum())
print("Q4 — Revenue: first orders vs repeat orders")
print(f"First orders: {inr(first_rev)}, repeat orders: {inr(repeat_rev)}")
print(f"Repeat orders are {pct2(repeat_rev, first_rev + repeat_rev)}% "
      f"of revenue")
print()

# ---- Q5: best and worst mature cohort ----------------------------------------
mature = cohort.loc["2026-01":"2026-08"]
best_month = mature["repeat_rate"].idxmax()
worst_month = mature["repeat_rate"].idxmin()
print("Q5 — Best and worst cohort (mature cohorts only, Jan-Aug 2026)")
print(f"Best: {best_month} — {mature.loc[best_month, 'repeat_rate']}% "
      f"({int(mature.loc[best_month, 'repeaters'])} of "
      f"{int(mature.loc[best_month, 'customers'])} came back)")
print(f"Worst: {worst_month} — {mature.loc[worst_month, 'repeat_rate']}% "
      f"({int(mature.loc[worst_month, 'repeaters'])} of "
      f"{int(mature.loc[worst_month, 'customers'])} came back)")
print()

# ---- Q6: repeat rate by first-order category ---------------------------------
print("Q6 — Repeat rate by first-order category")
by_cat = cust.groupby("first_category").agg(
    customers=("orders", "count"),
    repeaters=("came_back", "sum"))
by_cat["repeat_rate"] = [
    pct2(r, c) for r, c in zip(by_cat["repeaters"], by_cat["customers"])]
print(by_cat.sort_values("repeat_rate", ascending=False).to_string())
print()

# ---- Chart: repeat rate by cohort month, cohort size on the bars ------------
fig, ax = plt.subplots(figsize=(10, 5.5))
months = list(cohort.index)
rates = cohort["repeat_rate"].tolist()
sizes = cohort["customers"].tolist()
bars = ax.bar(months, rates, color="#1f77b4")
ax.set_ylabel("Repeat rate (%)")
ax.set_xlabel("First-order month (cohort)")
ax.set_title("Repeat rate by cohort month — Jan-Nov 2026")
ax.set_ylim(0, max(rates) * 1.25)
for bar, rate, size in zip(bars, rates, sizes):
    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1,
            f"{rate}%\n(n={size})", ha="center", va="bottom", fontsize=8)
ax.grid(axis="y", alpha=0.3)
fig.tight_layout()
fig.savefig("chart.svg")
print("Chart saved: chart.svg — repeat rate by cohort month, "
      "with cohort size on each bar")
