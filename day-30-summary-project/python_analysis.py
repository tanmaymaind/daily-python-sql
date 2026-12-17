# Day 30 - Summary Project (Python side)
# Full flow in one script: clean the data, answer 6 questions,
# and make 4 charts. The same questions are answered in SQL
# in queries.sql, and both answers must match.

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

df = pd.read_csv("data/store_orders.csv")
print("Raw rows:", len(df))

# --- Cleaning ---
# 1. Remove duplicate order_id rows, keep the first one
df = df.drop_duplicates(subset="order_id", keep="first")

# 2. Remove rows where amount does not match quantity * price - discount
df = df[df["amount"] == df["quantity"] * df["price"] - df["discount"]]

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

# Q2. Which category brings the most revenue?
print("\nQ2 revenue by category:")
category = delivered.groupby("category")["amount"].sum()
category = category.sort_values(ascending=False)
for name, value in category.items():
    share = round(value * 100 / total_revenue, 2)
    print(name, "Rs.", int(value), share, "%")

# Q3. How did revenue move month by month? Which month was best?
print("\nQ3 revenue by month:")
delivered = delivered.copy()
delivered["month"] = delivered["order_date"].dt.strftime("%Y-%m")
monthly = delivered.groupby("month")["amount"].sum()
for name, value in monthly.items():
    print(name, "Rs.", int(value))
print("Best month:", monthly.idxmax(), "Rs.", int(monthly.max()))

# Q4. Which city brings the most revenue?
print("\nQ4 revenue by city:")
city = delivered.groupby("city")["amount"].sum()
city = city.sort_values(ascending=False)
for name, value in city.items():
    share = round(value * 100 / total_revenue, 2)
    print(name, "Rs.", int(value), share, "%")

# Q5. Which category gets returned the most?
print("\nQ5 return rate by category:")
for name, group in df.groupby("category"):
    returned = len(group[group["status"] == "Returned"])
    rate = round(returned * 100 / len(group), 2)
    print(name, returned, "returned of", len(group), "=", rate, "%")

# Q6. Top 5 products by revenue, and how many customers ordered
# more than once?
print("\nQ6 top 5 products by revenue:")
product = delivered.groupby("product")["amount"].sum()
product = product.sort_values(ascending=False).head(5)
for name, value in product.items():
    print(name, "Rs.", int(value))

orders_per_customer = delivered.groupby("customer_id").size()
repeat_customers = int((orders_per_customer > 1).sum())
print("Q6 customers who ordered more than once:", repeat_customers,
      "of", len(orders_per_customer))

# --- 4 charts ---
# Chart 1: monthly revenue (line - trend over time)
plt.figure(figsize=(8, 4))
plt.plot(monthly.index, monthly.values / 100000, marker="o")
plt.title("Delivered revenue by month (2025)")
plt.xlabel("Month")
plt.ylabel("Revenue (Rs. lakh)")
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig("chart1.svg")
plt.close()

# Chart 2: revenue by category (bar - compare groups)
plt.figure(figsize=(8, 4))
plt.bar(category.index, category.values / 100000)
plt.title("Delivered revenue by category")
plt.xlabel("Category")
plt.ylabel("Revenue (Rs. lakh)")
plt.tight_layout()
plt.savefig("chart2.svg")
plt.close()

# Chart 3: order value spread (histogram - distribution)
plt.figure(figsize=(8, 4))
plt.hist(delivered["amount"], bins=30)
plt.title("How big is a typical order?")
plt.xlabel("Order amount (Rs.)")
plt.ylabel("Number of orders")
plt.tight_layout()
plt.savefig("chart3.svg")
plt.close()

# Chart 4: revenue by city (bar - compare groups)
plt.figure(figsize=(8, 4))
plt.bar(city.index, city.values / 100000)
plt.title("Delivered revenue by city")
plt.xlabel("City")
plt.ylabel("Revenue (Rs. lakh)")
plt.xticks(rotation=30)
plt.tight_layout()
plt.savefig("chart4.svg")
plt.close()

print("\nCharts saved: chart1.svg chart2.svg chart3.svg chart4.svg")
