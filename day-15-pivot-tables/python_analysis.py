"""Day 15 — Pivot Tables: electronics retail chain (Python / pandas).

Business question: a small electronics chain sells across 4 regions
(West, North, South, East) — which region sells what, and where should
it push stock next? A pivot table turns the long list of 1,230 orders
into a grid — categories down the side, regions across the top — so
the pattern jumps out.

Dataset: data/sales.csv (1,230 rows, 8 columns), an Indian electronics
retail chain's orders, Jan-Nov 2026, 4 categories (Mobile, Laptop,
Accessories, Home Appliances) and 12 cities in 4 regions (synthetic
practice data, seed 15). Same 6 business questions as queries.sql —
answers must match the SQL run. revenue = qty * unit_price, computed
here, not stored.

Cleaning (identical in both scripts):
  1. drop rows with a missing unit_price,
  2. drop rows with qty <= 0 or unit_price <= 0 (wrong entries),
  3. drop duplicate order_id values (keep the first).
Rows with a missing city are KEPT — the region is still known, so
they still count in the region pivots.
"""
from decimal import Decimal, ROUND_HALF_UP

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def inr(x):
    return f"Rs. {x:,.2f}"


def inr_int(x):
    return f"Rs. {int(round(x)):,}"


REGIONS = ["West", "North", "South", "East"]
CATEGORIES = ["Mobile", "Laptop", "Accessories", "Home Appliances"]

df = pd.read_csv("data/sales.csv", parse_dates=["date"])
raw_rows = len(df)
df = df.dropna(subset=["unit_price"])
df = df[(df["qty"] > 0) & (df["unit_price"] > 0)]
df = df.drop_duplicates(subset=["order_id"], keep="first")
df["revenue"] = df["qty"] * df["unit_price"]
df["month"] = df["date"].dt.strftime("%Y-%m")
df["half"] = np.where(df["date"].dt.month <= 6, "H1", "H2")
print(f"Raw rows: {raw_rows}, clean orders: {len(df)}, "
      f"total revenue: {inr(df['revenue'].sum())}")
print()

# ---- Q1: revenue pivot — region x category, with totals -------------------
print("Q1 — Revenue pivot: region x category (Rs.)")
q1 = df.pivot_table(index="region", columns="category",
                    values="revenue", aggfunc="sum",
                    margins=True, margins_name="Total")
q1 = q1.reindex(REGIONS + ["Total"])[CATEGORIES + ["Total"]]
print(q1.astype(int).to_string())
print()

# ---- Q2: units sold pivot — region x category -----------------------------
print("Q2 — Units sold pivot: region x category")
q2 = df.pivot_table(index="region", columns="category",
                    values="qty", aggfunc="sum",
                    margins=True, margins_name="Total")
q2 = q2.reindex(REGIONS + ["Total"])[CATEGORIES + ["Total"]]
print(q2.astype(int).to_string())
print()

# ---- Q3: average order value pivot — region x category --------------------
# Means are computed from exact integer sums / counts with Decimal, so a
# value like Rs. 8,895.525 rounds half-up to 8,895.53 — the same rule the
# SQL side uses (see queries.sql). A plain float mean rounds the other
# way in SQLite and the two runs disagree by one paisa (found while
# testing: North Accessories).
print("Q3 — Average order value pivot: region x category (Rs.)")
q3_sum = df.pivot_table(index="region", columns="category",
                        values="revenue", aggfunc="sum")
q3_n = df.pivot_table(index="region", columns="category",
                      values="revenue", aggfunc="count")
q3 = pd.DataFrame(index=REGIONS, columns=CATEGORIES, dtype=float)
for r in REGIONS:
    for c in CATEGORIES:
        q3.loc[r, c] = float(
            (Decimal(int(q3_sum.loc[r, c])) / Decimal(int(q3_n.loc[r, c]))
             ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
print(q3.to_string())
print()

# ---- Q4: best month for each category -------------------------------------
print("Q4 — Best month for each category (by revenue)")
monthly = df.pivot_table(index="category", columns="month",
                         values="revenue", aggfunc="sum").fillna(0)
best = monthly.idxmax(axis=1)
for cat in CATEGORIES:
    print(f"{cat}: {best[cat]} — {inr_int(monthly.loc[cat, best[cat]])}")
print()

# ---- Q5: each category's share of its region's revenue --------------------
print("Q5 — Top category's share of each region's revenue (%)")
reg_cat = df.pivot_table(index="region", columns="category",
                         values="revenue", aggfunc="sum").fillna(0)
reg_total = reg_cat.sum(axis=1)
share = reg_cat.div(reg_total, axis=0) * 100
for region in REGIONS:
    top = share.loc[region].idxmax()
    share_pct = float(
        (Decimal(int(reg_cat.loc[region, top])) * 100
         / Decimal(int(reg_total[region]))
         ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    print(f"{region}: {top} leads with "
          f"{share_pct}% "
          f"({inr_int(reg_cat.loc[region, top])} of "
          f"{inr_int(reg_total[region])})")
print()

# ---- Q6: revenue growth H1 -> H2 per category ----------------------------
print("Q6 — Revenue growth H1 (Jan-Jun) -> H2 (Jul-Nov) per category (%)")
q6 = df.pivot_table(index="category", columns="half",
                    values="revenue", aggfunc="sum").fillna(0)
for cat in CATEGORIES:
    h1_rev, h2_rev = q6.loc[cat, "H1"], q6.loc[cat, "H2"]
    growth = float(
        (Decimal(int(h2_rev) - int(h1_rev)) * 100 / Decimal(int(h1_rev))
         ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    print(f"{cat}: H1 {inr_int(h1_rev)} -> H2 {inr_int(h2_rev)} "
          f"({growth:+}%)")
print()

# ---- Chart: grouped bars — revenue by region, split by category -----------
fig, ax = plt.subplots(figsize=(10, 5.5))
x = np.arange(len(REGIONS))
width = 0.2
colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"]
for i, cat in enumerate(CATEGORIES):
    vals = [q1.loc[r, cat] / 1e5 for r in REGIONS]
    ax.bar(x + (i - 1.5) * width, vals, width, label=cat,
           color=colors[i])
ax.set_xticks(x)
ax.set_xticklabels(REGIONS)
ax.set_ylabel("Revenue (Rs. lakh)")
ax.set_title("Revenue by region and category — Jan-Nov 2026")
ax.legend(title="Category")
ax.grid(axis="y", alpha=0.3)
fig.tight_layout()
fig.savefig("chart.svg")
print("Chart saved: chart.svg — grouped bars of revenue by region, "
      "split by category")
