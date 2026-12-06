"""Day 19 — same rolling-average questions as python_analysis.py, but
in SQL (SQLite).

Loads data/orders.csv into an in-memory SQLite database and runs every
query from queries.sql, printing the same Q1-Q6 lines as the pandas
script. The answers must match the pandas run exactly (money in whole
rupees, averages and percentages rounded to 2 decimals).

Cleaning is done inside queries.sql with the `cleaned` view — same
rules as the Python script:
  1. drop rows with a missing order_date,
  2. drop rows with a missing amount,
  3. drop rows with amount <= 0 (negative and zero amounts are wrong
     entries, not real orders),
  4. drop duplicate order_id values (keep the first row loaded).
The daily series is built on a complete calendar (recursive CTE), so
zero-sale days count as Rs. 0. The 7-day rolling average is AVG over
the current row and the 6 preceding calendar days; the first 6 days
have no rolling value.
"""
import re
import sqlite3

import pandas as pd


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


df = pd.read_csv("data/orders.csv")
con = sqlite3.connect(":memory:")
df.to_sql("orders", con, index=False)

with open("queries.sql") as f:
    sql = f.read()

# Split into statements, keeping the "-- Qn" marker that precedes each
# question's SELECT so results can be printed in the same wording as
# the pandas script. Comment lines are stripped BEFORE splitting on
# ";", because comments may contain semicolons of their own.
clean_lines = []
statements = []
for ln in sql.splitlines():
    m = re.match(r"\s*--\s*(Q\d)\b", ln)
    if m:
        # sentinel line: marks the next statement with its question
        clean_lines.append("__MARKER_%s__" % m.group(1))
    if ln.strip().startswith("--"):
        continue
    clean_lines.append(ln)
clean_sql = "\n".join(clean_lines)
pending_q = None
for stmt in clean_sql.split(";"):
    stmt = stmt.strip()
    if not stmt:
        continue
    m = re.match(r"__MARKER_(Q\d)__\s*", stmt)
    if m:
        pending_q = m.group(1)
        stmt = stmt[m.end():].strip()
        if not stmt:
            continue
    statements.append((pending_q, stmt))
    pending_q = None

results = {}
for current_q, stmt in statements:
    cur = con.execute(stmt)
    if cur.description is None or current_q is None:
        continue
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    if len(rows) == 1:
        results[current_q] = dict(zip(cols, rows[0]))

q1 = results["Q1"]
print("Q1  Overview: %s total revenue over %d days; %d days with sales, "
      "%d zero-sale days; average daily revenue %s; best day %s (%s); "
      "worst day with sales %s (%s)"
      % (money(q1["total"]), q1["n_days"], q1["days_with_sales"],
         q1["zero_days"], money2(q1["avg_daily"]), q1["best_day"],
         money(q1["best_rev"]), q1["worst_day"], money(q1["worst_rev"])))

q2 = results["Q2"]
print("Q2  7-day rolling average: first full week (ending 2026-01-07) %s; "
      "last week (ending 2026-06-29) %s; change %s (%s%%)"
      % (money2(q2["first_roll"]), money2(q2["last_roll"]),
         money2(q2["roll_change"]), q2["roll_change_pct"]))

q3 = results["Q3"]
print("Q3  Daily vs trend: on %d of %d days (%.2f%%) daily revenue was "
      "above its own 7-day rolling average; biggest spike %s — daily %s "
      "vs rolling %s (%s above trend)"
      % (q3["n_above"], q3["n_rolling_days"], q3["pct_above"],
         q3["spike_day"], money(q3["spike_daily"]), money2(q3["spike_roll"]),
         money2(q3["spike_diff"])))

q4 = results["Q4"]
print("Q4  Best 7-day window ends %s (%s average per day); worst 7-day "
      "window ends %s (%s)"
      % (q4["best_win_day"], money2(q4["best_win_val"]),
         q4["worst_win_day"], money2(q4["worst_win_val"])))

q5 = results["Q5"]
print("Q5  Weekend vs weekday: weekend days average %s per day, weekdays "
      "%s; weekends bring %.2f%% of all revenue"
      % (money2(q5["wknd_avg"]), money2(q5["wkday_avg"]), q5["wknd_share"]))

q6 = results["Q6"]
print("Q6  Zero-sale days: %d days had no orders. Skipping them instead "
      "of counting Rs. 0 overstates the 7-day rolling average on %d of "
      "%d days — by %s at most, on %s (%s vs %s). At the end of the "
      "series both agree (%s) because the last 7 days had no closure"
      % (q6["zero_days"], q6["n_gap_days"], q6["n_compared"],
         money2(q6["max_gap"]), q6["max_gap_day"], money2(q6["skip_at_max"]),
         money2(q6["cal_at_max"]), money2(q6["last_roll"])))
