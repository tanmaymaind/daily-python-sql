# Day 29 - Build Your Own Dataset (Python side)
# The dataset was made by make_dataset.py. Here I clean it and answer
# 6 questions. The same questions are answered in SQL in queries.sql.

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

df = pd.read_csv("data/tiffin_orders.csv")
print("Raw rows:", len(df))

# --- Cleaning ---
# 1. Remove duplicate order_id rows, keep the first one
df = df.drop_duplicates(subset="order_id", keep="first")

# 2. Remove rows with missing or wrong amount
df = df[df["amount"].notna()]
df = df[df["amount"] > 0]

# 3. Fix city spelling: " mumbai " and "MUMBAI" both become "Mumbai"
df["city"] = df["city"].astype(str).str.strip().str.title()
df["city"] = df["city"].replace({"Nan": "Unknown", "": "Unknown"})

# 4. Missing channel becomes "Unknown"
df["channel"] = df["channel"].fillna("Unknown")

print("Clean rows:", len(df))

df["order_date"] = pd.to_datetime(df["order_date"])
delivered = df[df["status"] == "Delivered"]

# Q1. Total delivered orders, revenue and average order value?
total_orders = len(delivered)
total_revenue = int(delivered["amount"].sum())
avg_order = round(delivered["amount"].mean(), 2)
print("\nQ1 delivered orders:", total_orders)
print("Q1 total revenue: Rs.", total_revenue)
print("Q1 average order value: Rs.", avg_order)

# Q2. Which city brings the most revenue?
print("\nQ2 revenue by city:")
city = delivered.groupby("city")["amount"].sum().sort_values(ascending=False)
for name, value in city.items():
    share = round(value * 100 / total_revenue, 2)
    print(name, "Rs.", int(value), share, "%")

# Q3. Which meal type sells most - Veg, Non-Veg or Jain?
print("\nQ3 orders and revenue by meal type:")
meal = delivered.groupby("meal_type").agg(
    orders=("order_id", "count"), revenue=("amount", "sum"))
meal = meal.sort_values("revenue", ascending=False)
for name, row in meal.iterrows():
    share = round(row["orders"] * 100 / total_orders, 2)
    print(name, int(row["orders"]), "orders", share, "% Rs.", int(row["revenue"]))

# Q4. Weekday vs weekend - when do people order tiffin?
df["day_type"] = "Weekend"
df.loc[df["order_date"].dt.dayofweek < 5, "day_type"] = "Weekday"
delivered = df[df["status"] == "Delivered"]
print("\nQ4 weekday vs weekend (delivered):")
for name in ["Weekday", "Weekend"]:
    part = delivered[delivered["day_type"] == name]
    share = round(len(part) * 100 / total_orders, 2)
    print(name, len(part), "orders", share, "% Rs.", int(part["amount"].sum()))

# Q5. Which channel has the most cancellations?
print("\nQ5 cancellation rate by channel:")
for name, part in df.groupby("channel"):
    cancelled = len(part[part["status"] == "Cancelled"])
    rate = round(cancelled * 100 / len(part), 2)
    print(name, len(part), "orders,", cancelled, "cancelled,", rate, "%")

# Q6. Is the business growing month by month?
delivered = delivered.copy()
delivered["month"] = delivered["order_date"].dt.strftime("%Y-%m")
print("\nQ6 monthly delivered orders and revenue:")
monthly = delivered.groupby("month").agg(
    orders=("order_id", "count"), revenue=("amount", "sum"))
last_revenue = None
for name, row in monthly.iterrows():
    if last_revenue is None:
        growth = "-"
    else:
        growth = str(round((row["revenue"] - last_revenue) * 100 / last_revenue, 2)) + " %"
    print(name, int(row["orders"]), "orders Rs.", int(row["revenue"]), "growth", growth)
    last_revenue = row["revenue"]

# Small design check: did my planned patterns show up?
print("\nDesign check:")
print("Lunch share of clean orders:",
      round(len(df[df["plan_type"] == "Lunch"]) * 100 / len(df), 2), "%")
print("UPI share of clean orders:",
      round(len(df[df["payment_method"] == "UPI"]) * 100 / len(df), 2), "%")

# Chart: monthly revenue
plt.figure(figsize=(8, 4.5))
plt.bar(monthly.index, monthly["revenue"] / 100000, color="#e67e22")
plt.title("Tiffin service revenue by month (Jan-Jun 2026)")
plt.xlabel("Month")
plt.ylabel("Revenue (Rs. lakh)")
plt.tight_layout()
plt.savefig("chart.svg")
print("\nSaved chart.svg")
