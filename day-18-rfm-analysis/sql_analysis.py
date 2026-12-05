"""Day 18 — same RFM questions as python_analysis.py, but in SQL
(SQLite).

Loads data/orders.csv into an in-memory SQLite database and runs every
query from queries.sql, printing the results. The answers must match
the pandas run exactly (money in whole rupees, percentages and
averages rounded to 2 decimals, half-up from exact integers).

Cleaning is done inside queries.sql with the `cleaned` view — same
rules as the Python script:
  1. drop rows with a missing order_date,
  2. drop rows with a missing amount,
  3. drop rows with amount <= 0 (negative and zero amounts are wrong
     entries, not real orders),
  4. drop duplicate order_id values (keep the first row loaded).
Scores are NTILE(5) quintiles, ties broken on customer_id, exactly
as the pandas sort does.
"""
import sqlite3

import pandas as pd

df = pd.read_csv("data/orders.csv")
con = sqlite3.connect(":memory:")
df.to_sql("orders", con, index=False)

with open("queries.sql") as f:
    sql = f.read()

for stmt in sql.split(";"):
    # strip comment lines first, so a statement preceded by comments still runs
    lines = [ln for ln in stmt.splitlines() if not ln.strip().startswith("--")]
    stmt = "\n".join(lines).strip()
    if not stmt:
        continue
    cur = con.execute(stmt)
    if cur.description is None:
        continue
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    print(" | ".join(cols))
    for row in rows:
        print(" | ".join(str(v) for v in row))
    print()
