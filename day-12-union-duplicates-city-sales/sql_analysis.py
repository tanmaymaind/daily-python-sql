"""Day 12 — UNION and duplicates: merging two city sales files (SQL / SQLite).

Loads data/mumbai_sales.csv and data/pune_sales.csv into one in-memory
SQLite table (Mumbai rows first, then Pune — same order as the pandas
concat in python_analysis.py), builds the cleaned views exactly the way
python_analysis.py cleans the CSVs, then runs every query from
queries.sql. Answers must match python_analysis.py. Empty amount values
in the CSVs become NULL.
"""
import csv
import sqlite3

with open("data/mumbai_sales.csv", newline="") as f:
    mum = list(csv.DictReader(f))
with open("data/pune_sales.csv", newline="") as f:
    pun = list(csv.DictReader(f))

for r in mum + pun:
    r["quantity"] = int(r["quantity"]) if r["quantity"] else None
    r["unit_price"] = int(r["unit_price"]) if r["unit_price"] else None
    r["amount"] = int(r["amount"]) if r["amount"] else None

conn = sqlite3.connect(":memory:")
conn.execute("""
    CREATE TABLE sales (
        seq INTEGER,
        source_file TEXT,
        order_id TEXT, order_date TEXT, customer_name TEXT,
        product TEXT, category TEXT, city TEXT,
        quantity INTEGER, unit_price INTEGER, amount INTEGER
    )
""")

seq = 0
rows = []
for r in mum:
    seq += 1
    rows.append((seq, "mumbai", r["order_id"], r["order_date"], r["customer_name"],
                 r["product"], r["category"], r["city"], r["quantity"],
                 r["unit_price"], r["amount"]))
for r in pun:
    seq += 1
    rows.append((seq, "pune", r["order_id"], r["order_date"], r["customer_name"],
                 r["product"], r["category"], r["city"], r["quantity"],
                 r["unit_price"], r["amount"]))
conn.executemany("INSERT INTO sales VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)

# Same cleaning as python_analysis.py, as views every query can use.
# `valid`: stacked rows minus missing / non-positive amounts.
# `cleaned`: `valid` deduplicated on order_id, keeping the first row
# (lowest seq = Mumbai file first), via ROW_NUMBER().
conn.execute("""
    CREATE VIEW valid AS
    SELECT seq, source_file, order_id, order_date, customer_name,
           product, category, city, quantity, unit_price, amount
    FROM sales
    WHERE amount IS NOT NULL AND amount > 0
""")
conn.execute("""
    CREATE VIEW cleaned AS
    SELECT seq, source_file, order_id, order_date, customer_name,
           product, category, city, quantity, unit_price, amount
    FROM (
        SELECT *, ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY seq) AS rn
        FROM valid
    )
    WHERE rn = 1
""")
conn.commit()

print(f"Raw rows: {conn.execute('SELECT COUNT(*) FROM sales').fetchone()[0]}")
print(f"Clean unique orders: {conn.execute('SELECT COUNT(*) FROM cleaned').fetchone()[0]}")
print()

with open("queries.sql") as f:
    sql = f.read()

statements = [s.strip() for s in sql.split(";") if s.strip()]

for stmt in statements:
    header = [ln.strip() for ln in stmt.splitlines()
              if ln.strip().startswith("-- Q")]
    if header:
        print(header[0].lstrip("- ").strip())
    cur = conn.execute(stmt)
    cols = [d[0] for d in cur.description]
    print(" | ".join(cols))
    for row in cur.fetchall():
        print(" | ".join(str(v) for v in row))
    print()

conn.close()
