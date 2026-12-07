"""Day 20 — same percentile and top-N questions as python_analysis.py,
but in SQL (SQLite).

Loads data/product_sales.csv and data/employees.csv into an in-memory
SQLite database and runs every query from queries.sql, printing the
same Q1-Q6 lines as the pandas script, plus the full top-3-per-category
table. The answers must match the pandas run exactly (money in whole
rupees, percentages rounded to 2 decimals).

Cleaning is done inside queries.sql with the `cleaned_sales` and
`cleaned_emp` views — same rules as the Python script. Percentiles use
the nearest-rank method with the integer formula
rank = (p * n + 99) / 100, identical in both scripts, so there is no
floating-point quantile method to disagree about.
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


sales = pd.read_csv("data/product_sales.csv")
emp = pd.read_csv("data/employees.csv")
con = sqlite3.connect(":memory:")
sales.to_sql("product_sales", con, index=False)
emp.to_sql("employees", con, index=False)

with open("queries.sql") as f:
    sql = f.read()

# Split into statements, keeping the "-- Qn" / "-- TABLE" marker that
# precedes each question's SELECT so results can be printed in the
# same wording as the pandas script. Comment lines are stripped BEFORE
# splitting on ";", because comments may contain semicolons of their
# own.
clean_lines = []
statements = []
for ln in sql.splitlines():
    m = re.match(r"\s*--\s*(Q\d|TABLE)\b", ln)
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
    m = re.match(r"__MARKER_(Q\d|TABLE)__\s*", stmt)
    if m:
        pending_q = m.group(1)
        stmt = stmt[m.end():].strip()
        if not stmt:
            continue
    statements.append((pending_q, stmt))
    pending_q = None

results = {}
table_rows = []
for current_q, stmt in statements:
    cur = con.execute(stmt)
    if cur.description is None or current_q is None:
        continue
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    if current_q == "TABLE":
        table_rows = rows
        continue
    if len(rows) == 1:
        results[current_q] = dict(zip(cols, rows[0]))

q1 = results["Q1"]
print("Q1  Overview: %d clean sale rows, %d products in %d categories, "
      "total revenue %s; %d clean employees in %d departments, total "
      "monthly salary bill %s"
      % (q1["n_sales"], q1["n_products"], q1["n_cats"],
         money(q1["total_rev"]), q1["n_emp"], q1["n_depts"],
         money(q1["total_salary"])))

q2 = results["Q2"]
print("Q2  Top 3 per category: %d products. Best-selling product "
      "overall is %s (%s, %s). The top 3 of every category together "
      "bring %s — %.2f%% of all revenue"
      % (q2["n_top3"], q2["best_product"], q2["best_category"],
         money(q2["best_rev"]), money(q2["top3_rev"]), q2["top3_share"]))

q3 = results["Q3"]
print("Q3  Salary percentiles (nearest-rank, %d employees): P10 %s, "
      "P25 %s, P50 (median) %s, P75 %s, P90 %s"
      % (q1["n_emp"], money(q3["p10"]), money(q3["p25"]),
         money(q3["p50"]), money(q3["p75"]), money(q3["p90"])))

q4 = results["Q4"]
print("Q4  Top 10%% earners: %d employees earn %s or more (the P90 "
      "salary). Together they take %s — %.2f%% of the whole salary "
      "bill. Most of them sit in %s (%d of them)"
      % (q4["n_top"], money(q4["p90"]), money(q4["top_sal"]),
         q4["top_share"], q4["top_dept"], q4["top_dept_n"]))

q5 = results["Q5"]
print("Q5  Products above their category's 75th percentile: %d of %d "
      "products earn more than their category's P75 product. Together "
      "they bring %s — %.2f%% of all revenue"
      % (q5["n_above"], q5["n_products"], money(q5["above_rev"]),
         q5["above_share"]))

q6 = results["Q6"]
print("Q6  Salary percentiles by department: highest median salary is "
      "%s (%s), lowest is %s (%s). Widest pay gap (P90 minus P10) is "
      "in %s (%s)"
      % (q6["hi_med_dept"], money(q6["hi_med"]),
         q6["lo_med_dept"], money(q6["lo_med"]),
         q6["wide_dept"], money(q6["wide_gap"])))

print("TOP3 TABLE")
for cat, product, revenue in table_rows:
    print("%s | %s | %s" % (cat, product, inr(revenue)))
