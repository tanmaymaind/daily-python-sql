"""Day 13 — Exploratory Data Analysis (EDA) on ~5,000 Indian retail orders.

Business question: we have 5,040 rows of sales data from an Indian
retail store (Jan–Oct 2026) and we have never really looked at it —
what is actually in this data, what is dirty, what is normal, and
what stands out as unusual?

Dataset: data/sales.csv (5,040 rows, 11 columns), an Indian retail
store's orders across 5 categories and 8 cities (synthetic practice
data, seed 42). Same 6 business questions as queries.sql — answers
must match the SQL run.

Cleaning (identical in both scripts):
  1. drop rows with a missing amount,
  2. drop rows with amount <= 0 or quantity <= 0 (wrong entries),
  3. drop duplicate order_id values (keep the first).
Rows with a missing city or payment method are KEPT — they do not
change revenue, they just cannot be grouped by city/payment.

EDA steps (Python-led): describe(), missing-value counts, duplicate
check, outlier check (mean + 3 x population std), and correlation.
"""
from decimal import Decimal, ROUND_HALF_UP

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def round2(x):
    """Round half-up to 2 decimals, like SQLite ROUND()."""
    return float(Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def inr(x):
    return f"Rs. {x:,.2f}"


df = pd.read_csv("data/sales.csv")
print(f"Q1 — Shape: {df.shape[0]} rows x {df.shape[1]} columns")
print(f"     Columns: {', '.join(df.columns)}")
print(f"     Date range: {df['order_date'].min()} to {df['order_date'].max()}")
print("     Missing values per column:")
for col in df.columns:
    n = int(df[col].isna().sum())
    if n:
        print(f"       {col}: {n} missing ({round2(100 * n / len(df))}%)")
n_dup_ids = int(df.duplicated(subset=["order_id"]).sum())
print(f"     Duplicate order_id rows: {n_dup_ids}")
print()
print("     describe() — numeric columns:")
print(df[["quantity", "unit_price", "discount_pct", "amount"]]
      .describe().round(2).to_string())
print()

# --- cleaning ---
n_missing = int(df["amount"].isna().sum())
df = df.dropna(subset=["amount"])
n_bad = int(((df["amount"] <= 0) | (df["quantity"] <= 0)).sum())
df = df[(df["amount"] > 0) & (df["quantity"] > 0)]
n_dup = int(df.duplicated(subset=["order_id"]).sum())
clean = df.drop_duplicates(subset=["order_id"], keep="first")
print(f"Rows dropped: {n_missing} missing amount, {n_bad} amount/quantity <= 0, "
      f"{n_dup} duplicate order_id rows")
print(f"Clean orders: {len(clean)}")
print()

# Q2: clean totals
total_rev = round2(clean["amount"].sum())
aov = round2(clean["amount"].mean())
median_amt = round2(clean["amount"].median())
print(f"Q2 — Clean orders: {len(clean)}")
print(f"     Total revenue: {inr(total_rev)}")
print(f"     Average order value: {inr(aov)}")
print(f"     Median order value: {inr(median_amt)} (mean is "
      f"{round2(aov / median_amt)}x the median — the average is pulled up by big orders)")
print()

# Q3: revenue by category
cat = clean.groupby("category")["amount"].agg(["sum", "count"]).sort_values("sum", ascending=False)
cat["sum"] = cat["sum"].apply(round2)
print("Q3 — Revenue by category (clean):")
for name, row in cat.iterrows():
    print(f"     {name}: {inr(row['sum'])} ({round2(100 * row['sum'] / total_rev)}%), "
          f"{int(row['count'])} orders")
top_cat = cat.index[0]
print(f"     Top category: {top_cat} — {inr(cat.loc[top_cat, 'sum'])}, "
      f"{round2(100 * cat.loc[top_cat, 'sum'] / total_rev)}% of revenue")
print()

# Q4: revenue by city (rows with missing city are excluded by groupby)
city = clean.groupby("city")["amount"].agg(["sum", "count"]).sort_values("sum", ascending=False)
city["sum"] = city["sum"].apply(round2)
print("Q4 — Revenue by city (clean; rows with missing city excluded):")
for name, row in city.iterrows():
    print(f"     {name}: {inr(row['sum'])} ({round2(100 * row['sum'] / total_rev)}%), "
          f"{int(row['count'])} orders")
top_city = city.index[0]
print(f"     Top city: {top_city} — {inr(city.loc[top_city, 'sum'])}, "
      f"{round2(100 * city.loc[top_city, 'sum'] / total_rev)}% of revenue")
print(f"     Orders with no city recorded: {int(clean['city'].isna().sum())}")
print()

# Q5: monthly revenue
clean = clean.copy()
clean["month"] = pd.to_datetime(clean["order_date"]).dt.strftime("%Y-%m")
monthly = clean.groupby("month")["amount"].sum().apply(round2)
print("Q5 — Revenue by month (clean):")
for m, v in monthly.items():
    print(f"     {m}: {inr(v)}")
best_m, worst_m = monthly.idxmax(), monthly.idxmin()
print(f"     Best month: {best_m} ({inr(monthly[best_m])}); "
      f"worst: {worst_m} ({inr(monthly[worst_m])})")
print()

# Q6: outliers (mean + 3 x population std) and correlation
mean_amt = clean["amount"].mean()
std_amt = clean["amount"].std(ddof=0)
threshold = round2(mean_amt + 3 * std_amt)
outliers = clean[clean["amount"] > threshold]
out_rev = round2(outliers["amount"].sum())
print(f"Q6 — Outliers: mean {inr(round2(mean_amt))}, std {inr(round2(std_amt))}, "
      f"threshold (mean + 3*std) = {inr(threshold)}")
print(f"     Orders above the threshold: {len(outliers)} "
      f"({round2(100 * len(outliers) / len(clean))}% of orders)")
print(f"     Their revenue: {inr(out_rev)} "
      f"({round2(100 * out_rev / total_rev)}% of total revenue)")
print(f"     Largest single order: {inr(round2(clean['amount'].max()))}")
r_qty_amt = round(float(clean["quantity"].corr(clean["amount"])), 4)
r_price_qty = round(float(clean["unit_price"].corr(clean["quantity"])), 4)
print(f"     Correlation quantity vs amount: {r_qty_amt}")
print(f"     Correlation unit_price vs quantity: {r_price_qty}")
print()

# --- chart: histogram of clean order amounts ---
cap = 200000
shown = clean[clean["amount"] <= cap]["amount"]
off_chart = int((clean["amount"] > cap).sum())
fig, ax = plt.subplots(figsize=(9, 4.6))
ax.hist(shown, bins=50, color="#2e86ab", edgecolor="white", linewidth=0.4)
ax.axvline(median_amt, color="#e67e22", linestyle="--", linewidth=1.6,
           label=f"Median {inr(median_amt)}")
ax.axvline(aov, color="#c0392b", linestyle="--", linewidth=1.6,
           label=f"Mean {inr(aov)}")
ax.axvline(threshold, color="#27ae60", linestyle=":", linewidth=1.8,
           label=f"Outlier line {inr(threshold)}")
ax.set_xlim(0, cap)
ax.set_xlabel("Order amount (Rs.)")
ax.set_ylabel("Number of orders")
ax.set_title("Order amounts are right-skewed — most orders are small, a few are huge")
ax.legend(fontsize=9)
fig.tight_layout()
fig.savefig("chart.svg")
print(f"Chart saved to chart.svg ({off_chart} orders above Rs. 2,00,000 sit "
      f"beyond the chart's right edge)")
