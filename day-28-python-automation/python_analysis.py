# Day 28 - Python Automation
# One script does the full job: read the CSV, clean it, answer the
# questions, save a summary file and make a chart. No manual steps.
# Run it again next month with a new orders.csv and it just works.

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

# Step 1: read the file
df = pd.read_csv("data/orders.csv")
raw_rows = len(df)
print("Raw rows:", raw_rows)

# Step 2: clean the data
# remove duplicate orders (keep the first copy)
df = df.drop_duplicates(subset="order_id", keep="first")
duplicates_removed = raw_rows - len(df)

# remove rows where amount is missing or wrong (0 or negative)
df = df[df["amount"].notna() & (df["amount"] > 0)].copy()
bad_amount_removed = raw_rows - duplicates_removed - len(df)

# fix city and status spelling: " mumbai " / "MUMBAI" -> "Mumbai"
df["city"] = df["city"].fillna("Unknown")
df["city"] = df["city"].str.strip().str.title()
df.loc[df["city"] == "", "city"] = "Unknown"
df["status"] = df["status"].str.strip().str.title()
missing_city = (df["city"] == "Unknown").sum()

print("Duplicates removed:", duplicates_removed)
print("Bad amount rows removed:", bad_amount_removed)
print("Missing city filled as Unknown:", missing_city)
print("Clean orders:", len(df))

# only Delivered orders are real revenue
delivered = df[df["status"] == "Delivered"]

# Q1: total revenue and average order value
total_revenue = int(delivered["amount"].sum())
aov = round(total_revenue / len(delivered), 2)
print("\nQ1: Delivered orders:", len(delivered),
      "| Total revenue: Rs.", f"{total_revenue:,}",
      "| Average order value: Rs.", f"{aov:,.2f}")

# Q2: revenue by city (top 3)
city_revenue = delivered.groupby("city")["amount"].sum().sort_values(ascending=False)
print("\nQ2: Top cities by revenue:")
for city, value in city_revenue.head(3).items():
    share = round(value * 100 / total_revenue, 2)
    print("   ", city, "- Rs.", f"{int(value):,}", f"({share}%)")

# Q3: revenue by category
category_revenue = delivered.groupby("category")["amount"].sum().sort_values(ascending=False)
print("\nQ3: Revenue by category:")
for category, value in category_revenue.items():
    share = round(value * 100 / total_revenue, 2)
    print("   ", category, "- Rs.", f"{int(value):,}", f"({share}%)")

# Q4: returns and cancelled orders
returned = df[df["status"] == "Returned"]
cancelled = df[df["status"] == "Cancelled"]
return_rate = round(len(returned) * 100 / (len(delivered) + len(returned)), 2)
print("\nQ4: Returned orders:", len(returned), f"({return_rate}% of shipped orders)",
      "| Returned amount: Rs.", f"{int(returned['amount'].sum()):,}",
      "| Cancelled orders:", len(cancelled))

# Q5: best product by revenue
product_revenue = delivered.groupby("product")["amount"].sum().sort_values(ascending=False)
best_product = product_revenue.index[0]
best_product_revenue = int(product_revenue.iloc[0])
best_product_units = int(delivered[delivered["product"] == best_product]["quantity"].sum())
print("\nQ5: Best product:", best_product,
      "- Rs.", f"{best_product_revenue:,}", "| Units sold:", best_product_units)

# Q6: best day, and October vs November
daily_revenue = delivered.groupby("order_date")["amount"].sum().sort_values(ascending=False)
best_day = daily_revenue.index[0]
best_day_revenue = int(daily_revenue.iloc[0])
delivered = delivered.copy()
delivered["month"] = delivered["order_date"].str[:7]
monthly = delivered.groupby("month")["amount"].sum()
oct_revenue = int(monthly["2026-10"])
nov_revenue = int(monthly["2026-11"])
change = round((nov_revenue - oct_revenue) * 100 / oct_revenue, 2)
print("\nQ6: Best day:", best_day, "- Rs.", f"{best_day_revenue:,}",
      "| Oct: Rs.", f"{oct_revenue:,}",
      "| Nov: Rs.", f"{nov_revenue:,}", f"({change:+}%)")

# Step 3: save the summary to a file (this is the automation output)
summary_rows = [
    ["cleaning", "raw_rows", raw_rows],
    ["cleaning", "duplicates_removed", duplicates_removed],
    ["cleaning", "bad_amount_removed", bad_amount_removed],
    ["cleaning", "missing_city_filled", int(missing_city)],
    ["cleaning", "clean_orders", len(df)],
    ["total", "delivered_orders", len(delivered)],
    ["total", "total_revenue", total_revenue],
    ["total", "average_order_value", aov],
]
for city, value in city_revenue.items():
    summary_rows.append(["city_revenue", city, int(value)])
for category, value in category_revenue.items():
    summary_rows.append(["category_revenue", category, int(value)])
summary_rows.append(["returns", "returned_orders", len(returned)])
summary_rows.append(["returns", "return_rate_percent", return_rate])
summary_rows.append(["returns", "cancelled_orders", len(cancelled)])
summary_rows.append(["best_product", best_product, best_product_revenue])
summary_rows.append(["best_day", best_day, best_day_revenue])
summary_rows.append(["month_revenue", "2026-10", oct_revenue])
summary_rows.append(["month_revenue", "2026-11", nov_revenue])

# keep values as text so whole numbers do not become 1825.0
summary_rows = [[section, item, str(value)] for section, item, value in summary_rows]
summary = pd.DataFrame(summary_rows, columns=["section", "item", "value"])
summary.to_csv("summary_report.csv", index=False)
print("\nSaved summary_report.csv with", len(summary), "rows")

# Step 4: save the chart
plt.figure(figsize=(8, 4.5))
plt.bar(category_revenue.index, category_revenue.values / 100000, color="#2e7d32")
plt.title("Delivered revenue by category (Oct-Nov 2026)")
plt.ylabel("Revenue (Rs. lakh)")
plt.tight_layout()
plt.savefig("chart.svg")
print("Saved chart.svg")
