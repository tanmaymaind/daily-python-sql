"""Day 14 — Data Visualisation on ~2,400 Indian online-retail orders.

Business question: we have 2,430 orders from an Indian online
retail store (Jan-Nov 2026) — which chart shows what, and what does
each one tell us about the business? Today is a charts day: one bar
chart, one line chart, one scatter plot and one histogram, each
answering a different business question, with a line on when to use
which chart.

Dataset: data/orders.csv (2,430 rows, 11 columns), an Indian online
retail store's orders across 5 categories and 8 cities (synthetic
practice data, seed 14). Same 5 business questions as queries.sql —
answers must match the SQL run.

Cleaning (identical in both scripts):
  1. drop rows with a missing amount,
  2. drop rows with amount <= 0 or quantity <= 0 (wrong entries),
  3. drop duplicate order_id values (keep the first).
Rows with a missing city or payment method are KEPT — they do not
change revenue, they just cannot be grouped by city/payment.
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


def inr_short(x):
    """Short Indian labels for chart axes: Rs. 1.61 Cr / Rs. 14.36L."""
    if abs(x) >= 1e7:
        return f"Rs. {x / 1e7:.2f} Cr"
    if abs(x) >= 1e5:
        return f"Rs. {x / 1e5:.2f}L"
    if abs(x) >= 1e3:
        return f"Rs. {x / 1e3:.1f}K"
    return f"Rs. {x:,.0f}"


df = pd.read_csv("data/orders.csv")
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
total_rev = round2(clean["amount"].sum())
print(f"Total revenue (clean): {inr(total_rev)}")
print()

# Q1: revenue by category — BAR chart (compare values across groups)
cat = clean.groupby("category")["amount"].agg(["sum", "count"]).sort_values("sum", ascending=False)
cat["sum"] = cat["sum"].apply(round2)
print("Q1 — Revenue by category (clean) — bar chart:")
for name, row in cat.iterrows():
    print(f"     {name}: {inr(row['sum'])} ({round2(100 * row['sum'] / total_rev)}%), "
          f"{int(row['count'])} orders")
print(f"     Top category: {cat.index[0]} — {inr(cat.loc[cat.index[0], 'sum'])}, "
      f"{round2(100 * cat.loc[cat.index[0], 'sum'] / total_rev)}% of revenue")
print()

# Q2: monthly revenue — LINE chart (change over time)
clean = clean.copy()
clean["month"] = pd.to_datetime(clean["order_date"]).dt.strftime("%Y-%m")
monthly = clean.groupby("month")["amount"].agg(["sum", "count"]).sort_index()
monthly["sum"] = monthly["sum"].apply(round2)
print("Q2 — Revenue by month (clean) — line chart:")
for m, row in monthly.iterrows():
    print(f"     {m}: {inr(row['sum'])} ({int(row['count'])} orders)")
best_m, worst_m = monthly["sum"].idxmax(), monthly["sum"].idxmin()
print(f"     Best month: {best_m} ({inr(monthly.loc[best_m, 'sum'])}); "
      f"worst: {worst_m} ({inr(monthly.loc[worst_m, 'sum'])})")
print(f"     Change Jan -> Nov: {inr(monthly.loc['2026-01', 'sum'])} -> "
      f"{inr(monthly.loc['2026-11', 'sum'])} "
      f"({round2(100 * (monthly.loc['2026-11', 'sum'] - monthly.loc['2026-01', 'sum']) / monthly.loc['2026-01', 'sum'])}%)")
print()

# Q3: quantity vs amount — SCATTER plot (relationship between two numbers)
r_qty_amt = round(float(clean["quantity"].corr(clean["amount"])), 4)
print(f"Q3 — Quantity vs amount — scatter plot:")
print(f"     Correlation quantity vs amount: {r_qty_amt}")
print(f"     Average quantity per order: {round2(clean['quantity'].mean())} units")
print(f"     Average amount per order: {inr(round2(clean['amount'].mean()))}")
print(f"     Grocery: avg quantity {round2(clean[clean['category'] == 'Grocery']['quantity'].mean())} units, "
      f"avg amount {inr(round2(clean[clean['category'] == 'Grocery']['amount'].mean()))}")
print(f"     Electronics: avg quantity {round2(clean[clean['category'] == 'Electronics']['quantity'].mean())} units, "
      f"avg amount {inr(round2(clean[clean['category'] == 'Electronics']['amount'].mean()))}")
print()

# Q4: order-amount distribution — HISTOGRAM (shape of one number)
mean_amt = round2(clean["amount"].mean())
# Median in integer paise, not from a float average: the two middle
# amounts are 2540.17 and 2541.16, whose exact average is 2540.665.
# A float average of those two is 2540.664999... in binary, so
# SQLite ROUND() gives 2540.66 while Decimal half-up gives 2540.67.
# Averaging whole paise and rounding that keeps both sides on 2540.67.
amounts_sorted = np.sort(clean["amount"].values)
n_amt = len(amounts_sorted)
paise = np.round(amounts_sorted * 100).astype(int)
if n_amt % 2 == 1:
    median_amt = round2(paise[n_amt // 2] / 100)
else:
    median_amt = round2((paise[n_amt // 2 - 1] + paise[n_amt // 2]) / 200)
print(f"Q4 — Order amounts — histogram:")
print(f"     Mean order: {inr(mean_amt)}, median order: {inr(median_amt)} "
      f"(mean is {round2(mean_amt / median_amt)}x the median)")
print(f"     Smallest order: {inr(round2(clean['amount'].min()))}, "
      f"largest order: {inr(round2(clean['amount'].max()))}")
bands = [("under Rs. 1,000", clean["amount"] < 1000),
         ("Rs. 1,000 - 5,000", (clean["amount"] >= 1000) & (clean["amount"] < 5000)),
         ("Rs. 5,000 - 20,000", (clean["amount"] >= 5000) & (clean["amount"] < 20000)),
         ("Rs. 20,000 and above", clean["amount"] >= 20000)]
for label, mask in bands:
    n = int(mask.sum())
    print(f"     {label}: {n} orders ({round2(100 * n / len(clean))}%)")
print()

# Q5: revenue by payment method (table — no new chart needed)
pay = clean.groupby("payment_method")["amount"].agg(["sum", "count"]).sort_values("sum", ascending=False)
pay["sum"] = pay["sum"].apply(round2)
print("Q5 — Revenue by payment method (clean):")
for name, row in pay.iterrows():
    print(f"     {name}: {inr(row['sum'])} ({round2(100 * row['sum'] / total_rev)}%), "
          f"{int(row['count'])} orders")
print(f"     Top payment method: {pay.index[0]} — {inr(pay.loc[pay.index[0], 'sum'])}, "
      f"{round2(100 * pay.loc[pay.index[0], 'sum'] / total_rev)}% of revenue")
n_no_pay = int(clean["payment_method"].isna().sum())
if n_no_pay:
    print(f"     Orders with no payment method recorded: {n_no_pay} "
          f"({inr(round2(clean[clean['payment_method'].isna()]['amount'].sum()))})")
print()

# --- charts ---
# 1. Bar chart: revenue by category
fig, ax = plt.subplots(figsize=(9, 4.6))
bars = ax.bar(cat.index, cat["sum"], color="#2e86ab", edgecolor="white", linewidth=0.6)
ax.set_ylabel("Revenue (Rs.)")
ax.set_title("Revenue by category — Electronics earns most by far")
ax.yaxis.set_major_formatter(lambda v, p: inr_short(v))
for b, v in zip(bars, cat["sum"]):
    ax.text(b.get_x() + b.get_width() / 2, v + total_rev * 0.015,
            inr_short(v), ha="center", va="bottom", fontsize=9)
ax.set_ylim(0, cat["sum"].max() * 1.15)
fig.tight_layout()
fig.savefig("chart_bar.svg")
plt.close(fig)
print("Chart saved to chart_bar.svg (bar — compare categories)")

# 2. Line chart: monthly revenue
fig, ax = plt.subplots(figsize=(9, 4.6))
ax.plot(monthly.index, monthly["sum"], color="#2e86ab", marker="o",
        linewidth=2, markersize=5)
ax.set_ylabel("Revenue (Rs.)")
ax.set_title("Monthly revenue, Jan-Nov 2026 — the trend, not just the total")
ax.yaxis.set_major_formatter(lambda v, p: inr_short(v))
ax.grid(axis="y", linestyle="--", alpha=0.4)
plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
fig.tight_layout()
fig.savefig("chart_line.svg")
plt.close(fig)
print("Chart saved to chart_line.svg (line — change over time)")

# 3. Scatter plot: quantity vs amount, coloured by category
colors = {"Electronics": "#c0392b", "Grocery": "#27ae60", "Clothing": "#2e86ab",
          "Home & Kitchen": "#e67e22", "Beauty": "#8e44ad"}
fig, ax = plt.subplots(figsize=(9, 4.6))
for name, group in clean.groupby("category"):
    ax.scatter(group["quantity"], group["amount"], s=14, alpha=0.55,
               color=colors[name], label=name)
ax.set_xlabel("Quantity (units in the order)")
ax.set_ylabel("Order amount (Rs.)")
ax.set_title(f"Quantity vs amount — more units does NOT mean more money "
             f"(r = {r_qty_amt})")
ax.yaxis.set_major_formatter(lambda v, p: inr_short(v))
ax.legend(fontsize=9, markerscale=2)
fig.tight_layout()
fig.savefig("chart_scatter.svg")
plt.close(fig)
print("Chart saved to chart_scatter.svg (scatter — relationship between two numbers)")

# 4. Histogram: order amounts
cap = 50000
shown = clean[clean["amount"] <= cap]["amount"]
off_chart = int((clean["amount"] > cap).sum())
fig, ax = plt.subplots(figsize=(9, 4.6))
ax.hist(shown, bins=40, color="#2e86ab", edgecolor="white", linewidth=0.4)
ax.axvline(median_amt, color="#e67e22", linestyle="--", linewidth=1.6,
           label=f"Median {inr(median_amt)}")
ax.axvline(mean_amt, color="#c0392b", linestyle="--", linewidth=1.6,
           label=f"Mean {inr(mean_amt)}")
ax.set_xlim(0, cap)
ax.xaxis.set_major_formatter(lambda v, p: inr_short(v))
ax.set_xlabel("Order amount (Rs.)")
ax.set_ylabel("Number of orders")
ax.set_title("Order amounts are right-skewed — most orders are small, a few are huge")
ax.legend(fontsize=9)
fig.tight_layout()
fig.savefig("chart_histogram.svg")
plt.close(fig)
print(f"Chart saved to chart_histogram.svg (histogram — shape of one number; "
      f"{off_chart} orders above Rs. 50,000 sit beyond the chart's right edge)")
