"""Day 25 — same A/B test questions as python_analysis.py, but in
SQL (SQLite).

Loads the CSV into an in-memory SQLite database and runs every
statement from queries.sql, printing the same Q1-Q6 lines as the
pandas script. The answers must match the pandas run exactly.

One honest exception: SQLite has sqrt() but no erf(), so the SQL
computes z and the confidence interval, and this runner turns z
into the p-value with the same erf formula as the pandas script.
Money is counted in paise (integers) in both scripts.
"""
import math
import sqlite3

import pandas as pd


def rs(paise):
    """Integer paise -> 'Rs. 12,34,567.89' (Indian digit grouping)."""
    rupees, p = divmod(int(paise), 100)
    s = str(rupees)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts + [tail])
    return f"Rs. {s}.{p:02d}"


raw = pd.read_csv("data/experiment_users.csv", dtype=str,
                  keep_default_na=False)
con = sqlite3.connect(":memory:")
raw.to_sql("experiment_raw", con, index=False)

with open("queries.sql") as f:
    sql = f.read()

# Split into statements. Comment lines are stripped BEFORE splitting
# on ";", because comments may contain semicolons of their own.
clean_lines = [ln for ln in sql.splitlines()
               if not ln.strip().startswith("--")]
statements = [s.strip() for s in "\n".join(clean_lines).split(";")
              if s.strip()]

results = []
for stmt in statements:
    cur = con.execute(stmt)
    if stmt.upper().startswith("SELECT"):
        results.append(cur.fetchall())

q1 = results[0][0]
print(f"Q1 Groups: {q1[0]} rows, {q1[1]} clean users; "
      f"Group A (old page): {q1[2]} users, {q1[3]} ordered "
      f"({q1[4]}%); Group B (new page): {q1[5]} users, {q1[6]} "
      f"ordered ({q1[7]}%)")

q2 = results[1][0]
print(f"Q2 Difference: B converts {q2[0]} percentage points "
      f"higher than A, a relative lift of {q2[1]}%")

q3 = results[2][0]
z = q3[3]
p_value = 2 * (1 - 0.5 * (1 + math.erf(abs(z) / math.sqrt(2))))
verdict = ("significant at the 5% level" if p_value < 0.05
           else "not significant at the 5% level")
print(f"Q3 Is it real: z = {q3[0]}, p-value = {p_value:.4f} "
      f"({verdict}); 95% confidence interval for the difference: "
      f"{q3[1]} to {q3[2]} percentage points")

q4 = results[3][0]
print(f"Q4 Money: revenue per visitor A {rs(q4[0])} vs "
      f"B {rs(q4[1])}; average order value A {rs(q4[2])} "
      f"vs B {rs(q4[3])}; total revenue A {rs(q4[4])} "
      f"vs B {rs(q4[5])}")


def segment(rows):
    parts = []
    for i in range(0, len(rows), 2):
        (value, _, conv_a, n_a, pct_a), (_, _, conv_b, n_b, pct_b) = \
            rows[i], rows[i + 1]
        parts.append(f"{value}: A {conv_a}/{n_a} ({pct_a}%), "
                     f"B {conv_b}/{n_b} ({pct_b}%)")
    return "; ".join(parts)


print("Q5 By device: " + segment(results[4]))
print("Q6 By city: " + segment(results[5]))
