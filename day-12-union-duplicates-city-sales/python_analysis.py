"""Day 12 — UNION and duplicates: merging two city sales files (Python / pandas).

Business question: we merged the Mumbai and Pune sales files into one
report — but how many orders are counted twice, and what is our real
revenue?

Dataset: data/mumbai_sales.csv (618 rows) + data/pune_sales.csv (612 rows),
an Indian electronics/grocery/clothing store's orders, Jan–Nov 2026
(synthetic practice data, seed 42). Same 6 business questions as
queries.sql — answers must match the SQL run.

Cleaning (identical in both scripts):
  1. stack the two files with UNION ALL (pandas: pd.concat),
  2. drop rows with a missing amount,
  3. drop rows with amount <= 0 (wrong entries),
  4. drop duplicate order_id values (keep the first — Mumbai file first,
     then Pune, same order as the rows were loaded).

UNION vs UNION ALL: UNION removes exact duplicate rows, UNION ALL keeps
everything. But UNION alone is not enough here — a duplicate order_id
with a different amount would survive UNION, so the real fix is
deduplicating on order_id (Q3 shows both).
"""
from decimal import Decimal, ROUND_HALF_UP

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def round2(x):
    """Round half-up to 2 decimals, like SQLite ROUND()."""
    return float(Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def inr(x):
    return f"Rs. {x:,.0f}"


mum = pd.read_csv("data/mumbai_sales.csv")
pun = pd.read_csv("data/pune_sales.csv")
print(f"Raw rows: Mumbai file {len(mum)}, Pune file {len(pun)}")

# --- UNION ALL: stack both files ---
raw = pd.concat([mum, pun], ignore_index=True)
print(f"Q1 — UNION ALL rows (both files stacked): {len(raw)}")
print(f"     Mumbai {len(mum)} + Pune {len(pun)} = {len(raw)}")
print()

# --- cleaning ---
n_missing = raw["amount"].isna().sum()
raw = raw.dropna(subset=["amount"])
n_bad = (raw["amount"] <= 0).sum()
raw = raw[raw["amount"] > 0]
n_dup_rows = raw.duplicated(subset=["order_id"]).sum()
clean = raw.drop_duplicates(subset=["order_id"], keep="first")
print(f"Rows dropped: {n_missing} missing amount, {n_bad} amount <= 0, "
      f"{n_dup_rows} duplicate order_id rows")
print(f"Clean unique orders: {len(clean)}")
print()

# Q2: how many order_ids appear more than once?
dup_ids = raw[raw.duplicated(subset=["order_id"], keep=False)]
n_dup_ids = dup_ids["order_id"].nunique()
print(f"Q2 — order_ids appearing more than once: {n_dup_ids}")
print(f"     Extra rows they add: {n_dup_rows}")
print(f"     (each duplicated order_id appears exactly "
      f"{int(dup_ids.groupby('order_id').size().max())} times)")
print()

# Q3: UNION vs UNION ALL — unique orders after dedupe
exact_dup_rows = len(raw) - len(raw.drop_duplicates())
print(f"Q3 — UNION ALL keeps all {len(raw)} rows; UNION (exact-row dedupe) "
      f"would keep {len(raw.drop_duplicates())} rows")
print(f"     But exact-row dedupe only removes {exact_dup_rows} rows — "
      f"the real fix is dedupe on order_id:")
print(f"     Unique orders after order_id dedupe: {len(clean)}")
print()

# Q4: how much revenue was double-counted?
raw_total = raw["amount"].sum()
clean_total = clean["amount"].sum()
double_counted = raw_total - clean_total
print(f"Q4 — Raw total revenue (with duplicates): {inr(raw_total)}")
print(f"     Real revenue after dedupe: {inr(clean_total)}")
print(f"     Double-counted revenue: {inr(double_counted)} "
      f"({round2(100 * double_counted / raw_total)}% of the raw total)")
print()

# Q5: revenue by city, raw vs clean
raw_city = raw.groupby("city")["amount"].sum()
clean_city = clean.groupby("city")["amount"].sum()
print("Q5 — Revenue by city, raw vs clean:")
for city in ["Mumbai", "Pune"]:
    print(f"     {city}: raw {inr(raw_city[city])} -> clean {inr(clean_city[city])}, "
          f"double-counted {inr(raw_city[city] - clean_city[city])}")
bigger = clean_city.idxmax()
print(f"     Bigger city after cleaning: {bigger} ({inr(clean_city[bigger])}, "
      f"{round2(100 * clean_city[bigger] / clean_total)}% of real revenue)")
print()

# Q6: which category has the most duplicate orders?
dup_cat = (dup_ids.drop_duplicates(subset=["order_id"])
           .groupby("category").size().sort_values(ascending=False))
print("Q6 — Duplicate order_ids by product category:")
for cat, n in dup_cat.items():
    print(f"     {cat}: {n} duplicated orders")
print(f"     Worst category: {dup_cat.index[0]} ({dup_cat.iloc[0]} of {n_dup_ids})")
print()

# --- chart: raw vs clean revenue by city ---
cities = ["Mumbai", "Pune"]
raw_vals = [raw_city[c] for c in cities]
clean_vals = [clean_city[c] for c in cities]
x = range(len(cities))
fig, ax = plt.subplots(figsize=(9, 4.6))
w = 0.36
b1 = ax.bar([i - w / 2 for i in x], raw_vals, w, label="Raw (with duplicates)", color="#c0392b")
b2 = ax.bar([i + w / 2 for i in x], clean_vals, w, label="Clean (deduplicated)", color="#2e86ab")
for bars in (b1, b2):
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 300000,
                inr(bar.get_height()), ha="center", fontsize=9)
ax.set_xticks(list(x))
ax.set_xticklabels(cities)
ax.set_ylabel("Revenue (Rs.)")
ax.set_title("Raw vs real revenue by city — the red bar is inflated by duplicates")
ax.legend()
ax.set_ylim(0, max(raw_vals) * 1.18)
fig.tight_layout()
fig.savefig("chart.svg")
print("Chart saved to chart.svg")
