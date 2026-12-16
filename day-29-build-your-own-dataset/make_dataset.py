# Day 29 - Build Your Own Dataset
# This script makes the tiffin service dataset used in this exercise.
# I designed the data myself, so every pattern below is a choice:
#
# 1. A tiffin service sells mostly on working days, so weekdays get
#    more orders than weekends.
# 2. Lunch is bigger than dinner, because office and college
#    customers are the main buyers.
# 3. Most customers eat veg, some eat non-veg, a few eat Jain.
# 4. Mumbai is the biggest city, then Pune, Bengaluru and Delhi.
# 5. UPI is the most common payment, then cash, then card.
# 6. Orders grow a little every month, like a new business growing.
# 7. A few rows are dirty on purpose (duplicates, missing city or
#    channel, wrong amount, city spelling in small letters), because
#    real files are never fully clean.
#
# Seed 29 is fixed, so running this script again makes the same file.

import random
import csv
from datetime import date, timedelta

random.seed(29)

cities = ["Mumbai", "Pune", "Bengaluru", "Delhi"]
city_weights = [38, 27, 20, 15]

plans = ["Lunch", "Dinner", "Both"]
plan_weights = [55, 30, 15]
plan_price = {"Lunch": 120, "Dinner": 130, "Both": 220}

meals = ["Veg", "Non-Veg", "Jain"]
meal_weights = [62, 28, 10]
meal_extra = {"Veg": 0, "Non-Veg": 40, "Jain": 10}

channels = ["App", "WhatsApp", "Walk-in"]
channel_weights = [45, 40, 15]

payments = ["UPI", "Cash", "Card"]
payment_weights = [68, 22, 10]

rows = []
order_id = 1
start = date(2026, 1, 1)

# 181 days: 1 Jan 2026 to 30 Jun 2026
for day_number in range(181):
    today = start + timedelta(days=day_number)
    month = today.month

    # Base orders grow from about 7 a day in Jan to 12 a day in Jun
    base = 6 + month

    # Weekday = 0 to 4 (Mon to Fri). Weekends are quiet for tiffin.
    if today.weekday() < 5:
        order_count = int(base * 1.4) + random.randint(-2, 2)
    else:
        order_count = int(base * 0.55) + random.randint(-1, 1)

    for i in range(order_count):
        city = random.choices(cities, weights=city_weights)[0]
        plan = random.choices(plans, weights=plan_weights)[0]
        meal = random.choices(meals, weights=meal_weights)[0]
        channel = random.choices(channels, weights=channel_weights)[0]
        payment = random.choices(payments, weights=payment_weights)[0]
        customer_id = random.randint(1, 450)
        quantity = random.choices([1, 2, 3], weights=[80, 15, 5])[0]

        price = plan_price[plan] + meal_extra[meal]
        discount = random.choices([0, 10, 20, 30], weights=[70, 15, 10, 5])[0]
        amount = quantity * price - discount

        # About 8 out of 100 orders get cancelled
        if random.random() < 0.08:
            status = "Cancelled"
        else:
            status = "Delivered"

        rows.append([order_id, today.isoformat(), customer_id, city, plan,
                     meal, channel, payment, status, quantity, price,
                     discount, amount])
        order_id = order_id + 1

# --- Add dirty rows on purpose, like a real file ---
# 20 duplicate orders (same order_id again)
for i in range(20):
    rows.append(list(rows[random.randint(0, len(rows) - 1)]))

# 15 rows with missing city, 12 rows with missing channel
for i in range(15):
    rows[random.randint(0, len(rows) - 1)][3] = ""
for i in range(12):
    rows[random.randint(0, len(rows) - 1)][6] = ""

# 10 rows with a wrong amount (blank or negative)
for i in range(10):
    row = rows[random.randint(0, len(rows) - 1)]
    row[12] = random.choice(["", -50, 0])

# 40 rows where city spelling is messy: mumbai, MUMBAI, " Pune "
for i in range(40):
    row = rows[random.randint(0, len(rows) - 1)]
    if row[3] != "":
        row[3] = random.choice([row[3].lower(), row[3].upper(),
                                " " + row[3] + " "])

random.shuffle(rows)

with open("data/tiffin_orders.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["order_id", "order_date", "customer_id", "city",
                     "plan_type", "meal_type", "channel", "payment_method",
                     "status", "quantity", "price_per_meal", "discount",
                     "amount"])
    writer.writerows(rows)

print("Rows written:", len(rows))
