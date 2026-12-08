"""Day 21 — same date-series questions as python_analysis.py, but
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
zero-sale days count as Rs. 0. The longest zero-sale streak uses a
gaps-and-islands trick: row_number over all days minus row_number
over zero days is constant inside one streak.
"""
import re
import sqlite3

import pandas as pd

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
    if current_q in ("Q2", "Q4"):
        # multi-row answers: keep every row
        results[current_q] = [dict(zip(cols, r)) for r in rows]
    elif len(rows) == 1:
        results[current_q] = dict(zip(cols, rows[0]))

q1 = results["Q1"]
print("Q1  Overview: %s total revenue over %d calendar days; %d days with "
      "sales, %d zero-sale days (%.2f%%); true daily average %s vs naive "
      "average %s (only sale days); best day %s (%s); worst day with "
      "sales %s (%s)"
      % (money(q1["total"]), q1["n_days"], q1["days_with_sales"],
         q1["zero_days"], q1["pct_zero"],
         money2(q1["avg_true"]), money2(q1["avg_naive"]),
         q1["best_day"], money(q1["best_rev"]),
         q1["worst_day"], money(q1["worst_rev"])))

# Q2 rows come back keyed by strftime('%w'): 0=Sunday .. 6=Saturday.
# Print them Monday-first, like the pandas script.
wd = {r["wd"]: r for r in results["Q2"]}
order = [1, 2, 3, 4, 5, 6, 0]  # Mon .. Sun
print("Q2  Zero-sale days by weekday: %s"
      % "; ".join("%s %d of %d days zero"
                  % (WEEKDAYS[i], wd[w]["n_zero"], wd[w]["n_days"])
                  for i, w in enumerate(order)))

q3 = results["Q3"]
print("Q3  Zero-sale streaks: %d separate streaks; longest is %d days, "
      "%s to %s"
      % (q3["n_streaks"], q3["longest_len"], q3["longest_start"],
         q3["longest_end"]))

for row in results["Q4"]:
    print("Q4  %s: %d calendar days, %d sale days, %d zero days, revenue "
          "%s, true daily avg %s, naive avg %s"
          % (row["month"], row["cal_days"], row["sale_days"],
             row["zero_days"], money(row["revenue"]),
             money2(row["avg_true"]), money2(row["avg_naive"])))

q5 = results["Q5"]
print("Q5  Cost of missing days: the %d zero-sale days would have added "
      "%s at the average sale-day revenue — %.2f%% of the quarter's "
      "actual revenue"
      % (q5["zero_days"], money2(q5["potential"]), q5["potential_pct"]))

q6 = results["Q6"]
print("Q6  Bounce-back: %d of the %d days after a zero-sale day had "
      "sales, averaging %s per day vs %s on an average sale day"
      % (q6["n_after"], q6["zero_days"], money2(q6["after_avg"]),
         money2(q6["avg_naive"])))
