# Day 28 - same questions in SQL (SQLite).
# Loads the CSV into SQLite and runs every query from queries.sql.
# The printed answers must match python_analysis.py exactly.

import sqlite3

import pandas as pd

df = pd.read_csv("data/orders.csv")

con = sqlite3.connect(":memory:")
df.to_sql("orders_raw", con, index=False)

with open("queries.sql") as f:
    statements = [s.strip() for s in f.read().split(";") if s.strip()]

results = []
for stmt in statements:
    cur = con.execute(stmt)
    if cur.description is not None:  # a SELECT, not CREATE VIEW
        results.append(cur.fetchall())

raw_rows, duplicates, bad_amount, missing_city, clean = results[0][0]
print("Raw rows:", raw_rows)
print("Duplicates removed:", duplicates)
print("Bad amount rows removed:", bad_amount)
print("Missing city filled as Unknown:", missing_city)
print("Clean orders:", clean)

delivered_orders, total_revenue, aov = results[1][0]
print("\nQ1: Delivered orders:", delivered_orders,
      "| Total revenue: Rs.", f"{total_revenue:,}",
      "| Average order value: Rs.", f"{aov:,.2f}")

print("\nQ2: Top cities by revenue:")
for city, value, share in results[2]:
    print("   ", city, "- Rs.", f"{value:,}", f"({share}%)")

print("\nQ3: Revenue by category:")
for category, value, share in results[3]:
    print("   ", category, "- Rs.", f"{value:,}", f"({share}%)")

returned, return_rate, returned_amount, cancelled = results[4][0]
print("\nQ4: Returned orders:", returned, f"({return_rate}% of shipped orders)",
      "| Returned amount: Rs.", f"{returned_amount:,}",
      "| Cancelled orders:", cancelled)

best_product, best_revenue, best_units = results[5][0]
print("\nQ5: Best product:", best_product,
      "- Rs.", f"{best_revenue:,}", "| Units sold:", best_units)

best_day, best_day_revenue, oct_revenue, nov_revenue, change = results[6][0]
print("\nQ6: Best day:", best_day, "- Rs.", f"{best_day_revenue:,}",
      "| Oct: Rs.", f"{oct_revenue:,}",
      "| Nov: Rs.", f"{nov_revenue:,}", f"({change:+}%)")
