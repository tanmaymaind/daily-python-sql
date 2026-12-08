"""Day 21 — Date Series: Missing Dates (Python / pandas).

Business question: my general store's sales report only lists days that
had orders, so days with no sales simply vanish from it. How many days
had zero sales in Jan–Mar 2026, and what does the full picture look
like when every day in the quarter shows up as a row?

Dataset: data/orders.csv (1,682 rows, 5 columns), orders of an Indian
general (kirana) store, 1 Jan – 31 Mar 2026 (90 days), 8 cities,
5 categories (synthetic practice data, seed 21). The shop is closed
every Sunday, plus Republic Day (26 Jan), two Saturdays (10 Jan and
14 Feb, stock-out / family function), Holi (2–3 Mar) and one more
Saturday (21 Mar) — 19 zero-sale days in all.

Cleaning (identical in both scripts):
  1. drop rows with a missing order_date,
  2. drop rows with a missing amount,
  3. drop rows with amount <= 0 (negative and zero amounts are wrong
     entries, not real orders),
  4. drop duplicate order_id values (keep the first row loaded).
The daily series is built on a complete calendar (pd.date_range):
days with no orders count as Rs. 0 revenue, they are NOT skipped —
that is the whole point of the day. Same 6 business questions as
queries.sql — answers must match the SQL run.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

START = pd.Timestamp("2026-01-01")
END = pd.Timestamp("2026-03-31")
N_DAYS = 90
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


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


def money2(n):
    """Rupees with 2 decimals, Indian grouping: 12345.67 -> 12,345.67."""
    whole = int(n)
    frac = round((n - whole) * 100)
    if frac == 100:
        whole, frac = whole + 1, 0
    return "Rs. " + inr(whole) + ".%02d" % frac


# ---------------------------------------------------------------- load + clean
raw = pd.read_csv("data/orders.csv")
clean = raw.dropna(subset=["order_date", "amount"])
clean = clean[clean["amount"] > 0]
clean = clean.drop_duplicates(subset=["order_id"], keep="first").copy()
clean["amount"] = clean["amount"].astype(int)
clean["order_date"] = pd.to_datetime(clean["order_date"])

# ------------------------------------------- daily revenue, full calendar (90)
daily = clean.groupby("order_date")["amount"].sum()
calendar = pd.date_range(START, END, freq="D")
daily = daily.reindex(calendar, fill_value=0).astype(int)
daily.index.name = "sale_date"
is_zero = daily == 0

# ---------------------------------------------------------------- Q1 overview
total = int(daily.sum())
days_with_sales = int((daily > 0).sum())
zero_days = int(is_zero.sum())
pct_zero = round(100.0 * zero_days / N_DAYS, 2)
avg_true = round(total / N_DAYS, 2)              # every calendar day counts
avg_naive = round(total / days_with_sales, 2)    # only days that had sales
best_day, best_rev = daily.idxmax(), int(daily.max())
worst_day = daily[daily > 0].idxmin()
worst_rev = int(daily[daily > 0].min())

# ------------------------------------------------- Q2 zero days by weekday
cal_df = pd.DataFrame({"sale_date": calendar, "revenue": daily.values})
cal_df["weekday"] = cal_df["sale_date"].dt.dayofweek  # Mon=0 .. Sun=6
cal_df["is_zero"] = cal_df["revenue"] == 0
wd = (cal_df.groupby("weekday")["is_zero"]
      .agg(["sum", "count"])
      .reindex(range(7)))
wd_zero = [int(wd.loc[i, "sum"]) for i in range(7)]
wd_total = [int(wd.loc[i, "count"]) for i in range(7)]

# ------------------------------------------- Q3 longest zero-sale streak
# Gaps-and-islands: a new group starts whenever the zero/non-zero flag flips.
cal_df["grp"] = cal_df["is_zero"].ne(cal_df["is_zero"].shift()).cumsum()
streaks = (cal_df[cal_df["is_zero"]].groupby("grp")["sale_date"]
           .agg(["count", "min", "max"]))
n_streaks = len(streaks)
streaks = streaks.sort_values(["count", "min"], ascending=[False, True])
longest_len = int(streaks.iloc[0]["count"])
longest_start = streaks.iloc[0]["min"]
longest_end = streaks.iloc[0]["max"]

# ------------------------------------------------------------- Q4 by month
cal_df["month"] = cal_df["sale_date"].dt.strftime("%Y-%m")
monthly = cal_df.groupby("month").agg(
    cal_days=("revenue", "size"),
    sale_days=("is_zero", lambda s: int((~s).sum())),
    zero_days=("is_zero", "sum"),
    revenue=("revenue", "sum"))
monthly["avg_true"] = (monthly["revenue"] / monthly["cal_days"]).round(2)
monthly["avg_naive"] = (monthly["revenue"] / monthly["sale_days"]).round(2)

# --------------------------------------- Q5 what the missing days cost
# If the 19 zero days had earned the average sale-day revenue instead.
potential = round(zero_days * total / days_with_sales, 2)
potential_pct = round(100.0 * potential / total, 2)

# ------------------------------------------------- Q6 the day after a zero day
prev_zero = daily.shift(1) == 0
after = daily[prev_zero & (daily > 0)]
n_after = len(after)
after_avg = round(int(after.sum()) / n_after, 2)

# -------------------------------------------------------------------- print
print("Q1  Overview: %s total revenue over %d calendar days; %d days with "
      "sales, %d zero-sale days (%.2f%%); true daily average %s vs naive "
      "average %s (only sale days); best day %s (%s); worst day with "
      "sales %s (%s)"
      % (money(total), N_DAYS, days_with_sales, zero_days, pct_zero,
         money2(avg_true), money2(avg_naive),
         best_day.strftime("%Y-%m-%d"), money(best_rev),
         worst_day.strftime("%Y-%m-%d"), money(worst_rev)))
print("Q2  Zero-sale days by weekday: %s"
      % "; ".join("%s %d of %d days zero"
                  % (WEEKDAYS[i], wd_zero[i], wd_total[i]) for i in range(7)))
print("Q3  Zero-sale streaks: %d separate streaks; longest is %d days, "
      "%s to %s"
      % (n_streaks, longest_len, longest_start.strftime("%Y-%m-%d"),
         longest_end.strftime("%Y-%m-%d")))
for m, row in monthly.iterrows():
    print("Q4  %s: %d calendar days, %d sale days, %d zero days, revenue "
          "%s, true daily avg %s, naive avg %s"
          % (m, int(row["cal_days"]), int(row["sale_days"]),
             int(row["zero_days"]), money(int(row["revenue"])),
             money2(row["avg_true"]), money2(row["avg_naive"])))
print("Q5  Cost of missing days: the %d zero-sale days would have added "
      "%s at the average sale-day revenue — %.2f%% of the quarter's "
      "actual revenue"
      % (zero_days, money2(potential), potential_pct))
print("Q6  Bounce-back: %d of the %d days after a zero-sale day had "
      "sales, averaging %s per day vs %s on an average sale day"
      % (n_after, zero_days, money2(after_avg), money2(avg_naive)))

# --------------------------------------------------------------------- chart
fig, ax = plt.subplots(figsize=(10, 5.2))
ax.bar(daily.index, daily.values, color="#1f5fa8", width=0.9,
       label="Daily revenue")
zero_idx = daily.index[is_zero]
ax.scatter(zero_idx, [0] * len(zero_idx), color="#c0392b", marker="x",
           s=45, zorder=5, label="Zero-sale day (Rs. 0)")
ax.annotate("Longest gap: 3 days\n1–3 Mar (Holi weekend)",
            xy=(pd.Timestamp("2026-03-02"), 0),
            xytext=(pd.Timestamp("2026-02-08"), max(daily.values) * 0.62),
            fontsize=9, color="#922b21",
            arrowprops=dict(arrowstyle="->", color="#c0392b"))
ax.set_title("Daily revenue, Jan–Mar 2026 — the gaps are the 19 zero-sale days",
             fontsize=13)
ax.set_ylabel("Revenue (Rs.)")
ax.set_xlabel("Date")
ax.legend(loc="upper left", fontsize=9)
ax.grid(axis="y", alpha=0.3)
fig.tight_layout()
fig.savefig("chart.svg", format="svg")
print("Chart saved to chart.svg")
