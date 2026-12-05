"""Day 18 — RFM Analysis: Recency, Frequency, Monetary (Python / pandas).

Business question: an Indian online store has ~850 customers who
ordered through 2026 — who are the best customers, who is loyal, and
who is quietly drifting away? RFM scoring answers it: how recently
someone ordered (Recency), how often (Frequency), and how much they
spent (Monetary). Each customer gets a 1-5 score on each letter, and
the three scores together put them in a segment the store can act on.

Dataset: data/orders.csv (1,583 rows, 5 columns), orders of an Indian
online store, Jan-Nov 2026, 850 customers, 10 cities (synthetic
practice data, seed 18). Same 6 business questions as queries.sql —
answers must match the SQL run.

Cleaning (identical in both scripts):
  1. drop rows with a missing order_date,
  2. drop rows with a missing amount,
  3. drop rows with amount <= 0 (negative and zero amounts are wrong
     entries, not real orders),
  4. drop duplicate order_id values (keep the first row loaded).
Reference date ("today") is 2026-11-30, the last day in the data.
Scores are quintiles (NTILE 5): the most recent fifth of customers
scores R=5, the most frequent fifth scores F=5, the biggest spenders
score M=5. The pandas quintile code below follows SQLite NTILE
exactly — first groups take the extra row when the count does not
divide evenly — so both scripts agree.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

REF_DATE = date(2026, 11, 30)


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


def ntile(sorted_values, n=5):
    """SQLite NTILE(n) over rows already sorted by (value, customer_id):
    groups as even as possible, the first groups take the extra row."""
    count = len(sorted_values)
    base, rem = divmod(count, n)
    out = []
    for g in range(1, n + 1):
        out.extend([g] * (base + 1 if g <= rem else base))
    return out


def segment(r, f, m):
    if r >= 4 and f >= 4 and m >= 4:
        return "Best"
    if f >= 4 and r >= 3:
        return "Loyal"
    if r <= 2 and f >= 3:
        return "At risk"
    if r >= 4 and f <= 2:
        return "New"
    if r <= 2 and f <= 2:
        return "Lost"
    return "Others"


df = pd.read_csv("data/orders.csv", parse_dates=["order_date"])
raw_rows = len(df)
df = df.dropna(subset=["order_date"])
df = df.dropna(subset=["amount"])
df = df[df["amount"] > 0]
df = df.drop_duplicates(subset=["order_id"], keep="first")
df["amount"] = df["amount"].astype(int)
clean_orders = len(df)

rfm = df.groupby("customer_id").agg(
    last_order=("order_date", "max"),
    frequency=("order_id", "count"),
    monetary=("amount", "sum")).reset_index()
rfm["recency_days"] = (pd.Timestamp(REF_DATE) - rfm["last_order"]).dt.days

# Quintile scores — sort key matches the SQL ORDER BY exactly.
rfm = rfm.sort_values(["recency_days", "customer_id"]).reset_index(drop=True)
rfm["r_score"] = 6 - np.array(ntile(rfm["recency_days"]))
rfm = rfm.sort_values(["frequency", "customer_id"]).reset_index(drop=True)
rfm["f_score"] = np.array(ntile(rfm["frequency"]))
rfm = rfm.sort_values(["monetary", "customer_id"]).reset_index(drop=True)
rfm["m_score"] = np.array(ntile(rfm["monetary"]))
rfm["rfm_score"] = rfm["r_score"] + rfm["f_score"] + rfm["m_score"]
rfm["segment"] = [segment(r, f, m) for r, f, m
                  in zip(rfm["r_score"], rfm["f_score"], rfm["m_score"])]

n_customers = len(rfm)
total_revenue = int(rfm["monetary"].sum())
print(f"Raw rows: {raw_rows}, clean orders: {clean_orders}, "
      f"customers: {n_customers}")
print()

# ---- Q1: RFM overview -------------------------------------------------
print("Q1 — RFM overview (reference date 2026-11-30)")
print(f"Customers: {n_customers}")
print(f"Total revenue: {inr(total_revenue)}")
print(f"Avg recency: {avg2(int(rfm['recency_days'].sum()), n_customers)} days")
print(f"Avg frequency: {avg2(int(rfm['frequency'].sum()), n_customers)} orders")
print(f"Avg monetary: {inr(avg2(total_revenue, n_customers))} per customer")
print()

# ---- Q2: who scores 5 on each letter ----------------------------------
print("Q2 — Customers scoring 5 on each RFM letter")
for col, name in [("r_score", "Recency 5 (most recent fifth)"),
                  ("f_score", "Frequency 5 (most frequent fifth)"),
                  ("m_score", "Monetary 5 (biggest spenders)")]:
    n5 = int((rfm[col] == 5).sum())
    print(f"{name}: {n5} customers ({pct2(n5, n_customers)}%)")
perfect = int(((rfm["r_score"] == 5) & (rfm["f_score"] == 5)
               & (rfm["m_score"] == 5)).sum())
print(f"Perfect 555 (5 on all three): {perfect} customers")
print()

# ---- Q3: segments ------------------------------------------------------
print("Q3 — Customers and revenue by segment")
seg = rfm.groupby("segment").agg(
    customers=("customer_id", "count"),
    revenue=("monetary", "sum")).reset_index()
seg["revenue_share_pct"] = [pct2(r, total_revenue)
                            for r in seg["revenue"]]
seg["avg_monetary"] = [avg2(r, c) for r, c
                       in zip(seg["revenue"], seg["customers"])]
seg = seg.sort_values("revenue", ascending=False).reset_index(drop=True)
print(seg.to_string(index=False))
print()

# ---- Q4: Best customers ------------------------------------------------
best = rfm[rfm["segment"] == "Best"]
best_rev = int(best["monetary"].sum())
print("Q4 — Best customers")
print(f"Best customers: {len(best)} ({pct2(len(best), n_customers)}% "
      f"of customers), revenue {inr(best_rev)} "
      f"({pct2(best_rev, total_revenue)}% of total revenue)")
top5 = rfm.sort_values(["rfm_score", "monetary", "customer_id"],
                       ascending=[False, False, True]).head(5)
print("Top 5 customers by RFM score, then spend:")
for _, row in top5.iterrows():
    print(f"  {row['customer_id']}: R={int(row['r_score'])} "
          f"F={int(row['f_score'])} M={int(row['m_score'])} "
          f"(total {int(row['rfm_score'])}), "
          f"{inr(int(row['monetary']))}, last order "
          f"{int(row['recency_days'])} days ago")
print()

# ---- Q5: revenue at risk ------------------------------------------------
atrisk = rfm[rfm["segment"].isin(["At risk", "Lost"])]
atrisk_rev = int(atrisk["monetary"].sum())
print("Q5 — Revenue at risk (At risk + Lost customers)")
print(f"At-risk customers: {int((rfm['segment'] == 'At risk').sum())}, "
      f"Lost customers: {int((rfm['segment'] == 'Lost').sum())}")
print(f"Together: {len(atrisk)} customers "
      f"({pct2(len(atrisk), n_customers)}%), their past spend "
      f"{inr(atrisk_rev)} ({pct2(atrisk_rev, total_revenue)}% "
      f"of total revenue)")
print()

# ---- Q6: one-time buyers -------------------------------------------------
one_time = rfm[rfm["frequency"] == 1]
one_rev = int(one_time["monetary"].sum())
print("Q6 — One-time buyers (exactly 1 order)")
print(f"One-time buyers: {len(one_time)} customers "
      f"({pct2(len(one_time), n_customers)}% of customers), "
      f"revenue {inr(one_rev)} ({pct2(one_rev, total_revenue)}% "
      f"of total revenue)")
print()

# ---- Chart: revenue by segment -----------------------------------------
fig, ax = plt.subplots(figsize=(10, 5.5))
order = seg.sort_values("revenue", ascending=True)
colors = {"Best": "#2ca02c", "Loyal": "#1f77b4", "At risk": "#ff7f0e",
          "New": "#9467bd", "Lost": "#d62728", "Others": "#7f7f7f"}
bars = ax.barh(order["segment"],
               order["revenue"],
               color=[colors[s] for s in order["segment"]])
ax.set_xlabel("Revenue (Rs.)")
ax.set_title("Revenue by RFM segment — Jan-Nov 2026 orders")
for bar, rev, share in zip(bars, order["revenue"],
                           order["revenue_share_pct"]):
    ax.text(bar.get_width() + total_revenue * 0.01,
            bar.get_y() + bar.get_height() / 2,
            f"{inr(int(rev))} ({share}%)", va="center", fontsize=9)
ax.set_xlim(0, total_revenue * 0.42)
ax.grid(axis="x", alpha=0.3)
fig.tight_layout()
fig.savefig("chart.svg")
print("Chart saved: chart.svg — revenue by RFM segment")
