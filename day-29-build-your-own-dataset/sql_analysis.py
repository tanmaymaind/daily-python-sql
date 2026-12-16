# Day 29 - same questions in SQL (SQLite).
# Loads the CSV into SQLite and runs every query from queries.sql.
# The printed answers must match python_analysis.py exactly.

import sqlite3
import pandas as pd

df = pd.read_csv("data/tiffin_orders.csv")

con = sqlite3.connect(":memory:")
df.to_sql("orders_raw", con, index=False)

with open("queries.sql") as f:
    statements = [s.strip() for s in f.read().split(";") if s.strip()]

results = []
for stmt in statements:
    cur = con.execute(stmt)
    if cur.description is not None:  # a SELECT, not CREATE VIEW
        results.append(cur.fetchall())

print("Raw rows:", results[0][0][0])
print("Clean rows:", results[0][0][1])

orders, revenue, avg_order = results[1][0]
print("\nQ1 delivered orders:", orders)
print("Q1 total revenue: Rs.", revenue)
print("Q1 average order value: Rs.", avg_order)

print("\nQ2 revenue by city:")
for city, value, share in results[2]:
    print(city, "Rs.", value, share, "%")

print("\nQ3 orders and revenue by meal type:")
for meal, orders, share, value in results[3]:
    print(meal, orders, "orders", share, "% Rs.", value)

print("\nQ4 weekday vs weekend (delivered):")
for day_type, orders, share, value in results[4]:
    print(day_type, orders, "orders", share, "% Rs.", value)

print("\nQ5 cancellation rate by channel:")
for channel, orders, cancelled, rate in results[5]:
    print(channel, orders, "orders,", cancelled, "cancelled,", rate, "%")

print("\nQ6 monthly delivered orders and revenue:")
for month, orders, value, growth in results[6]:
    if growth is None:
        growth = "-"
    else:
        growth = str(growth) + " %"
    print(month, orders, "orders Rs.", value, "growth", growth)

print("\nDesign check:")
print("Lunch share of clean orders:", results[7][0][0], "%")
print("UPI share of clean orders:", results[7][0][1], "%")
