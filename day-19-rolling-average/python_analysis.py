"""Day 19 — Rolling Average: 7-Day Rolling Revenue (Python / pandas).

Business question: an Indian online grocery store's daily revenue jumps
up and down — a good day, then a quiet day. Is the business actually
growing, or is it just noise? A 7-day rolling average smooths out the
daily jumps and shows the real trend underneath.

Dataset: data/orders.csv (2,555 rows, 5 columns), orders of an Indian
online grocery store, 1 Jan – 29 Jun 2026 (180 days), 10 cities,
5 categories (synthetic practice data, seed 19). Same 6 business
questions as queries.sql — answers must match the SQL run.

Cleaning (identical in both scripts):
  1. drop rows with a missing order_date,
  2. drop rows with a missing amount,
  3. drop rows with amount <= 0 (negative and zero amounts are wrong
     entries, not real orders),
  4. drop duplicate order_id values (keep the first row loaded).
The daily series is built on a complete calendar: days with no orders
count as Rs. 0 revenue, they are NOT skipped — skipping them would
make the rolling average wrong (see Q6).
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

START = pd.Timestamp("2026-01-01")
END = pd.Timestamp("2026-06-29")
N_DAYS = 180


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

# ------------------------------------------------- daily revenue, full calendar
daily = clean.groupby("order_date")["amount"].sum()
calendar = pd.date_range(START, END, freq="D")
daily = daily.reindex(calendar, fill_value=0).astype(int)
daily.index.name = "sale_date"

rolling = daily.rolling(window=7).mean().round(2)  # first 6 days: NaN
has_rolling = rolling.dropna()

# ---------------------------------------------------------------- Q1 overview
total = int(daily.sum())
days_with_sales = int((daily > 0).sum())
zero_days = int((daily == 0).sum())
avg_daily = round(total / N_DAYS, 2)
best_day, best_rev = daily.idxmax(), int(daily.max())
worst_day = daily[daily > 0].idxmin()
worst_rev = int(daily[daily > 0].min())

# ------------------------------------------------- Q2 first vs last rolling week
first_roll = float(rolling.iloc[6])          # week ending 2026-01-07
last_roll = float(rolling.iloc[-1])          # week ending 2026-06-29
roll_change = round(last_roll - first_roll, 2)
roll_change_pct = round(100.0 * roll_change / first_roll, 2)

# ------------------------------------------------- Q3 daily vs its own trend
above = daily[has_rolling.index] > has_rolling
n_above = int(above.sum())
pct_above = round(100.0 * n_above / len(has_rolling), 2)
spike = (daily[has_rolling.index] - has_rolling)
spike_day = spike.idxmax()
spike_daily, spike_roll = int(daily[spike_day]), float(has_rolling[spike_day])
spike_diff = round(spike_daily - spike_roll, 2)

# ------------------------------------------------- Q4 best / worst 7-day windows
best_win_day = has_rolling.idxmax()
best_win_val = float(has_rolling.max())
worst_win_day = has_rolling.idxmin()
worst_win_val = float(has_rolling.min())

# ------------------------------------------------- Q5 weekend vs weekday
is_weekend = daily.index.dayofweek >= 5
wknd_avg = round(float(daily[is_weekend].mean()), 2)
wkday_avg = round(float(daily[~is_weekend].mean()), 2)
wknd_share = round(100.0 * float(daily[is_weekend].sum()) / total, 2)

# ------------------------------------------- Q6 what zero days do to the trend
# Rolling average two ways: counting zero-sale days as Rs. 0 (the
# calendar series) vs skipping them (rolling over order-days only).
# Compare the two series on every day where both exist.
order_days = daily[daily > 0]  # only days that had at least one order
skip_roll = order_days.rolling(7).mean().round(2)
compared = pd.DataFrame({"cal": rolling, "skip": skip_roll}).dropna()
compared["gap"] = (compared["skip"] - compared["cal"]).round(2)
n_compared = len(compared)
n_gap_days = int((compared["gap"] > 0).sum())
max_gap_day = compared["gap"].idxmax()
max_gap = float(compared.loc[max_gap_day, "gap"])
skip_at_max = float(compared.loc[max_gap_day, "skip"])
cal_at_max = float(compared.loc[max_gap_day, "cal"])
skip_last = float(skip_roll.iloc[-1])

# -------------------------------------------------------------------- print
print("Q1  Overview: %s total revenue over %d days; %d days with sales, "
      "%d zero-sale days; average daily revenue %s; best day %s (%s); "
      "worst day with sales %s (%s)"
      % (money(total), N_DAYS, days_with_sales, zero_days,
         money2(avg_daily), best_day.strftime("%Y-%m-%d"), money(best_rev),
         worst_day.strftime("%Y-%m-%d"), money(worst_rev)))
print("Q2  7-day rolling average: first full week (ending 2026-01-07) %s; "
      "last week (ending 2026-06-29) %s; change %s (%s%%)"
      % (money2(first_roll), money2(last_roll), money2(roll_change),
         roll_change_pct))
print("Q3  Daily vs trend: on %d of %d days (%.2f%%) daily revenue was "
      "above its own 7-day rolling average; biggest spike %s — daily %s "
      "vs rolling %s (%s above trend)"
      % (n_above, len(has_rolling), pct_above, spike_day.strftime("%Y-%m-%d"),
         money(spike_daily), money2(spike_roll), money2(spike_diff)))
print("Q4  Best 7-day window ends %s (%s average per day); worst 7-day "
      "window ends %s (%s)"
      % (best_win_day.strftime("%Y-%m-%d"), money2(best_win_val),
         worst_win_day.strftime("%Y-%m-%d"), money2(worst_win_val)))
print("Q5  Weekend vs weekday: weekend days average %s per day, weekdays "
      "%s; weekends bring %.2f%% of all revenue"
      % (money2(wknd_avg), money2(wkday_avg), wknd_share))
print("Q6  Zero-sale days: %d days had no orders. Skipping them instead "
      "of counting Rs. 0 overstates the 7-day rolling average on %d of "
      "%d days — by %s at most, on %s (%s vs %s). At the end of the "
      "series both agree (%s) because the last 7 days had no closure"
      % (zero_days, n_gap_days, n_compared, money2(max_gap),
         max_gap_day.strftime("%Y-%m-%d"), money2(skip_at_max),
         money2(cal_at_max), money2(last_roll)))

# --------------------------------------------------------------------- chart
fig, ax = plt.subplots(figsize=(10, 5.2))
ax.plot(daily.index, daily.values, color="#c9ced6", linewidth=0.8,
        label="Daily revenue")
ax.plot(has_rolling.index, has_rolling.values, color="#1f5fa8",
        linewidth=2.2, label="7-day rolling average")
ax.axvline(best_win_day, color="#d97706", linestyle="--", linewidth=1.2)
ax.annotate("Best 7-day window ends\n%s (%s/day)"
            % (best_win_day.strftime("%d %b %Y"), money2(best_win_val)),
            xy=(best_win_day, best_win_val),
            xytext=(best_win_day - pd.Timedelta(days=55), best_win_val + 2600),
            fontsize=9, color="#92400e",
            arrowprops=dict(arrowstyle="->", color="#d97706"))
ax.set_title("Daily revenue vs 7-day rolling average — Jan–Jun 2026",
             fontsize=13)
ax.set_ylabel("Revenue (Rs.)")
ax.set_xlabel("Date")
ax.legend(loc="upper left", fontsize=9)
ax.grid(axis="y", alpha=0.3)
fig.tight_layout()
fig.savefig("chart.svg", format="svg")
print("Chart saved to chart.svg")
