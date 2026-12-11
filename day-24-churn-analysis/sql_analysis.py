"""Day 24 — same churn questions as python_analysis.py, but in
SQL (SQLite).

Loads the two CSVs into an in-memory SQLite database and runs every
statement from queries.sql, printing the same Q1-Q6 lines as the
pandas script. The answers must match the pandas run exactly.

The whole exercise is one view, `customer_summary` (see
queries.sql): one row per customer with their order count, past
spend, last order date and churn status. Money is counted in paise
(integers) in both scripts, so a rupee never splits into fractions.
"""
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


cust = pd.read_csv("data/customers.csv", dtype=str, keep_default_na=False)
ordr = pd.read_csv("data/orders.csv", dtype=str, keep_default_na=False)

con = sqlite3.connect(":memory:")
cust.to_sql("customers_raw", con, index=False)
ordr.to_sql("orders_raw", con, index=False)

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
print(f"Q1 Overview: {q1[0]} customer rows ({q1[1]} unique), "
      f"{q1[2]} order rows, {q1[3]} clean orders; "
      f"{q1[4]} customers ordered at least once, "
      f"{q1[5]} never ordered; total revenue {rs(q1[6])}; "
      f"median days since last order {q1[7]}")

print("Q2 Status breakdown: " + "; ".join(
    f"{st}: {n} customers ({cp}%), past revenue {rs(spend)} ({rp}%)"
    for st, n, cp, spend, rp in results[1]))

q3 = results[2][0]
print(f"Q3 Revenue at risk: {q3[0]} customers ({q3[1]}% of "
      f"customers who ever ordered) have not ordered in 90+ days; "
      f"their past revenue is {rs(q3[2])} ({q3[3]}% of all "
      f"revenue); average past spend {rs(q3[4])} vs {rs(q3[5])} "
      f"for active customers; {q3[6]} of them ordered only once "
      f"({q3[7]}%)")

for label, rows in [("Q4 Risk by city", results[3]),
                    ("Q5 Risk by acquisition channel", results[4])]:
    print(label + ": " + "; ".join(
        f"{v}: {r} of {n} at risk/churned ({p}%), "
        f"past revenue {rs(s)}" for v, n, r, p, s in rows))

print("Q6 Top 5 win-back targets by past spend: " + "; ".join(
    f"{name} ({cid}, {city}, {status}, {days} days since last "
    f"order, {orders} orders, {rs(spend)})"
    for name, cid, city, status, days, orders, spend in results[5]))
