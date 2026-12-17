# Day 30 - Summary Project (SQL runner)
# Loads the CSV into SQLite, then runs every query from
# queries.sql one by one and prints the answers.

import csv
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("""
CREATE TABLE store_orders (
    order_id INTEGER, order_date TEXT, customer_id INTEGER,
    city TEXT, category TEXT, product TEXT, channel TEXT,
    payment_method TEXT, status TEXT, quantity INTEGER,
    price INTEGER, discount INTEGER, amount INTEGER
)
""")

with open("data/store_orders.csv") as f:
    rows = list(csv.DictReader(f))

for row in rows:
    conn.execute(
        "INSERT INTO store_orders VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (row["order_id"], row["order_date"], row["customer_id"],
         row["city"], row["category"], row["product"], row["channel"],
         row["payment_method"], row["status"], row["quantity"],
         row["price"], row["discount"], row["amount"]))

print("Raw rows loaded:", len(rows))

# Split queries.sql into single statements and run each one.
# The first statement makes the clean_orders view, the rest
# are the 6 questions (Q6 has two parts).
with open("queries.sql") as f:
    sql_text = f.read()

statements = [s.strip() for s in sql_text.split(";") if s.strip()]

for statement in statements:
    cursor = conn.execute(statement)
    if cursor.description is None:
        print("\nView clean_orders created.")
        clean_rows = conn.execute(
            "SELECT COUNT(*) FROM clean_orders").fetchone()[0]
        print("Clean rows:", clean_rows)
    else:
        print()
        for result_row in cursor.fetchall():
            print(result_row)
