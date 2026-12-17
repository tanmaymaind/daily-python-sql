# Day 30 - Summary Project: dataset maker
# One full year (2025) of orders for an Indian online store.
# This is synthetic practice data with seed 30, so the same file
# is made every run. Some dirty rows are added on purpose, like
# a real file: duplicates, missing city/channel, messy city
# spelling, and a few wrong amounts.

import random
import csv
from datetime import date, timedelta

random.seed(30)

cities = ["Mumbai", "Pune", "Delhi", "Bengaluru", "Hyderabad",
          "Chennai", "Ahmedabad", "Jaipur"]
city_weights = [22, 14, 18, 16, 11, 9, 6, 4]

# category -> (products with price, weight)
catalog = {
    "Electronics": ([("Smartphone", 14999), ("Earbuds", 1999),
                     ("Smart Watch", 4999), ("Laptop Stand", 1299)], 30),
    "Fashion": ([("T-Shirt", 799), ("Jeans", 1799),
                 ("Sneakers", 2499), ("Kurta", 1199)], 25),
    "Grocery": ([("Atta 10kg", 449), ("Rice 5kg", 399),
                 ("Cooking Oil 5L", 749), ("Dry Fruits 500g", 899)], 20),
    "Home": ([("Bedsheet Set", 999), ("Mixer Grinder", 3499),
              ("LED Lamp", 649), ("Storage Box", 499)], 15),
    "Beauty": ([("Face Wash", 299), ("Sunscreen", 449),
                ("Hair Oil", 349), ("Lipstick", 399)], 10),
}

channels = ["App", "Website", "WhatsApp"]
channel_weights = [55, 35, 10]
payments = ["UPI", "Card", "Cash on Delivery", "Net Banking"]
payment_weights = [52, 24, 18, 6]

rows = []
order_id = 30001
start = date(2025, 1, 1)

for day_number in range(365):
    today = start + timedelta(days=day_number)
    month = today.month
    # festive months (Oct, Nov) and December get more orders
    base = 14
    if month in (10, 11):
        base = 26
    elif month == 12:
        base = 20
    elif month in (6, 7):
        base = 11
    orders_today = base + random.randint(-4, 5)

    for i in range(orders_today):
        city = random.choices(cities, weights=city_weights)[0]
        category = random.choices(
            list(catalog.keys()),
            weights=[catalog[c][1] for c in catalog])[0]
        product, price = random.choice(catalog[category][0])
        quantity = random.choices([1, 2, 3], weights=[78, 17, 5])[0]
        # discount on about 35% of orders, 5% or 10% of the bill
        discount = 0
        if random.random() < 0.35:
            discount = int(quantity * price * random.choice([0.05, 0.10]))
        amount = quantity * price - discount

        # Fashion and Beauty get returned more than Grocery
        roll = random.random()
        if category in ("Fashion", "Beauty"):
            status = "Delivered" if roll < 0.82 else (
                "Returned" if roll < 0.94 else "Cancelled")
        elif category == "Grocery":
            status = "Delivered" if roll < 0.95 else (
                "Returned" if roll < 0.97 else "Cancelled")
        else:
            status = "Delivered" if roll < 0.90 else (
                "Returned" if roll < 0.96 else "Cancelled")

        rows.append({
            "order_id": order_id,
            "order_date": today.isoformat(),
            "customer_id": random.randint(1001, 2600),
            "city": city,
            "category": category,
            "product": product,
            "channel": random.choices(channels, weights=channel_weights)[0],
            "payment_method": random.choices(
                payments, weights=payment_weights)[0],
            "status": status,
            "quantity": quantity,
            "price": price,
            "discount": discount,
            "amount": amount,
        })
        order_id += 1

# --- dirty rows on purpose ---
# 40 duplicate orders (same order_id copied again)
for row in random.sample(rows, 40):
    rows.append(dict(row))

# 30 rows with missing city, 25 with missing channel
for row in random.sample(rows, 30):
    row["city"] = ""
for row in random.sample(rows, 25):
    row["channel"] = ""

# 60 rows with messy city spelling
for row in random.sample(rows, 60):
    if row["city"]:
        row["city"] = random.choice(
            [row["city"].lower(), row["city"].upper(),
             " " + row["city"] + " "])

# 15 rows with a wrong amount (does not match qty * price - discount)
for row in random.sample(rows, 15):
    row["amount"] = row["amount"] + random.choice([500, -300, 1000])

random.shuffle(rows)

with open("data/store_orders.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)

print("Rows written:", len(rows))
