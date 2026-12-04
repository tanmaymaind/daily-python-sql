"""Day 17 — Funnel Analysis: signup -> first order -> second order
(Python / pandas).

Business question: an Indian online grocery app signs up new users
every month — but how many actually place a first order, and how many
come back for a second one? This exercise walks users down the funnel
and asks where they drop off, which signup channel brings real
buyers, and how fast the first order happens.

Dataset: data/users.csv (3,040 rows, 7 columns), signups of an Indian
online grocery app, Jan-Nov 2026, 3,000 users, 5 signup channels
(Google Ads, Instagram, Organic, Referral, WhatsApp) and 10 cities
(synthetic practice data, seed 17). Same 6 business questions as
queries.sql — answers must match the SQL run.

Cleaning (identical in both scripts):
  1. drop rows with a missing signup_date,
  2. drop rows where the first order is dated before signup,
  3. drop rows with a second order but no first order,
  4. drop duplicate user_id values (keep the first row loaded).
Rows with a missing signup_channel are KEPT as "Unknown".
Note: orders are capped at 2026-11-30 in the data, so November
signups had the least time to reach the second order — the funnel's
last step is slightly censored for the newest signups, not broken.
"""
import statistics
from decimal import Decimal, ROUND_HALF_UP

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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


df = pd.read_csv("data/users.csv",
                 parse_dates=["signup_date", "first_order_date",
                              "second_order_date"])
raw_rows = len(df)
df = df.dropna(subset=["signup_date"])
df = df[df["first_order_date"].isna() |
        (df["first_order_date"] >= df["signup_date"])]
df = df[df["second_order_date"].isna() |
        df["first_order_date"].notna()]
df = df.drop_duplicates(subset=["user_id"], keep="first")
df["signup_channel"] = df["signup_channel"].fillna("Unknown")
df["first_order_amount"] = df["first_order_amount"].fillna(0).astype(int)
df["has_first"] = df["first_order_date"].notna()
df["has_second"] = df["second_order_date"].notna()

n_signups = len(df)
n_first = int(df["has_first"].sum())
n_second = int(df["has_second"].sum())
print(f"Raw rows: {raw_rows}, clean users: {n_signups}")
print()

# ---- Q1: users at each funnel step -----------------------------------
print("Q1 — Users at each funnel step")
print(f"Signed up: {n_signups}")
print(f"First order: {n_first} "
      f"({pct2(n_first, n_signups)}% of signups)")
print(f"Second order: {n_second} "
      f"({pct2(n_second, n_signups)}% of signups, "
      f"{pct2(n_second, n_first)}% of first-order users)")
print()

# ---- Q2: drop-off at each step ---------------------------------------
print("Q2 — Where do users drop off?")
print(f"Signup -> first order: lost {n_signups - n_first} users "
      f"({pct2(n_signups - n_first, n_signups)}%)")
print(f"First order -> second order: lost {n_first - n_second} users "
      f"({pct2(n_first - n_second, n_first)}%)")
print()

# ---- Q3: conversion by signup channel --------------------------------
print("Q3 — Conversion by signup channel")
by_chan = df.groupby("signup_channel").agg(
    signups=("user_id", "count"),
    first_orders=("has_first", "sum"),
    second_orders=("has_second", "sum"))
by_chan["signup_to_first_pct"] = [
    pct2(f, s) for f, s in zip(by_chan["first_orders"],
                               by_chan["signups"])]
by_chan["first_to_second_pct"] = [
    pct2(s2, f) if f else 0.0
    for f, s2 in zip(by_chan["first_orders"], by_chan["second_orders"])]
print(by_chan.sort_values("signup_to_first_pct",
                          ascending=False).to_string())
print()

# ---- Q4: how fast is the first order? --------------------------------
firsters = df[df["has_first"]].copy()
firsters["days_to_first"] = (
    firsters["first_order_date"] - firsters["signup_date"]).dt.days
median_first = statistics.median(firsters["days_to_first"])
print("Q4 — Days from signup to first order (first-order users only)")
print(f"Users with a first order: {len(firsters)}, "
      f"median: {median_first} days, "
      f"fastest: {int(firsters['days_to_first'].min())} days, "
      f"slowest: {int(firsters['days_to_first'].max())} days")
print()

# ---- Q5: first-order conversion by signup month ----------------------
df["signup_month"] = df["signup_date"].dt.strftime("%Y-%m")
print("Q5 — First-order conversion by signup month")
by_month = df.groupby("signup_month").agg(
    signups=("user_id", "count"),
    first_orders=("has_first", "sum"))
by_month["conversion_pct"] = [
    pct2(f, s) for f, s in zip(by_month["first_orders"],
                              by_month["signups"])]
print(by_month.to_string())
best_month = by_month["conversion_pct"].idxmax()
worst_month = by_month["conversion_pct"].idxmin()
print(f"Best month: {best_month} — "
      f"{by_month.loc[best_month, 'conversion_pct']}% "
      f"({int(by_month.loc[best_month, 'first_orders'])} of "
      f"{int(by_month.loc[best_month, 'signups'])})")
print(f"Worst month: {worst_month} — "
      f"{by_month.loc[worst_month, 'conversion_pct']}% "
      f"({int(by_month.loc[worst_month, 'first_orders'])} of "
      f"{int(by_month.loc[worst_month, 'signups'])})")
print()

# ---- Q6: first-order amount — repeaters vs one-time buyers -----------
repeaters = firsters[firsters["has_second"]]
one_time = firsters[~firsters["has_second"]]
rep_avg = avg2(int(repeaters["first_order_amount"].sum()),
               len(repeaters))
one_avg = avg2(int(one_time["first_order_amount"].sum()), len(one_time))
print("Q6 — First-order amount: repeaters vs one-time buyers")
print(f"Repeaters (2nd order): {len(repeaters)} users, "
      f"avg first order {inr(rep_avg)}")
print(f"One-time buyers: {len(one_time)} users, "
      f"avg first order {inr(one_avg)}")
print()

# ---- Chart: the funnel, one bar per step ------------------------------
fig, ax = plt.subplots(figsize=(10, 5.5))
steps = ["Signed up", "First order", "Second order"]
counts = [n_signups, n_first, n_second]
colors = ["#1f77b4", "#2ca02c", "#ff7f0e"]
bars = ax.barh(steps[::-1], counts[::-1], color=colors[::-1])
ax.set_xlabel("Users")
ax.set_title("Signup funnel — Jan-Nov 2026 signups")
labels = [f"{n_signups} users",
          f"{n_first} users ({pct2(n_first, n_signups)}% of signups)",
          f"{n_second} users ({pct2(n_second, n_signups)}% of signups, "
          f"{pct2(n_second, n_first)}% of first-order users)"]
for bar, label in zip(bars, labels[::-1]):
    ax.text(bar.get_width() + 40, bar.get_y() + bar.get_height() / 2,
            label, va="center", fontsize=9)
ax.set_xlim(0, max(counts) * 1.45)
ax.grid(axis="x", alpha=0.3)
fig.tight_layout()
fig.savefig("chart.svg")
print("Chart saved: chart.svg — funnel bars with users at each step")
