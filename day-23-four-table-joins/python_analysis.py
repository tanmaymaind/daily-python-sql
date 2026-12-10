"""Day 23 — 4-table JOIN: orders + customers + products + payments
(Python / pandas).

Business question: my shop takes orders, but the order table, the
customer table, the product table and the payment table all live
separately — so when I join all four together, how much money did we
actually collect, which payment method and which category brings it
in, and how much is stuck in unpaid or half-paid orders?

Dataset: data/ (synthetic practice data, seed 23):
  customers.csv  400 rows (customer_id, name, city, signup_date)
  products.csv    60 rows (product_id, product_name, category, price)
  orders.csv    1500 rows (order_id, customer_id, product_id,
                order_date, quantity)
  payments.csv  1505 rows (payment_id, order_id, payment_method,
                paid_amount, payment_date)
The mess was put in on purpose: 12 orders have no customer, 8 orders
point at product P999 which does not exist, 20 orders have no payment
at all, 10 orders were paid in two parts, and 15 payments point at
orders O9001-O9015 which do not exist. Same 6 business questions as
queries.sql — answers must match the SQL run.

Money is counted in paise (integers) in both scripts, so a rupee
never splits into fractions: billed = quantity * price, paid = the
sum of the order's payments. A payment row with amount 0 is a failed
payment — it counts as a payment row, but as Rs. 0 collected.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

cust = pd.read_csv("data/customers.csv", dtype=str, keep_default_na=False)
prod = pd.read_csv("data/products.csv", dtype=str, keep_default_na=False)
ordr = pd.read_csv("data/orders.csv", dtype=str, keep_default_na=False)
pay = pd.read_csv("data/payments.csv", dtype=str, keep_default_na=False)

cust["signup_date"] = pd.to_datetime(cust["signup_date"])
prod["price"] = prod["price"].astype(float)
ordr["quantity"] = ordr["quantity"].astype(int)
ordr["order_date"] = pd.to_datetime(ordr["order_date"])
ordr["customer_id"] = ordr["customer_id"].replace("", pd.NA)
pay["paid_amount"] = pay["paid_amount"].astype(float)
pay["payment_date"] = pd.to_datetime(pay["payment_date"])

price_by_id = dict(zip(prod["product_id"], prod["price"]))
cat_by_id = dict(zip(prod["product_id"], prod["category"]))
city_by_id = dict(zip(cust["customer_id"], cust["city"]))
name_by_id = dict(zip(cust["customer_id"], cust["name"]))

# ---- one row per order, with everything joined in ----
ordr["billed_paise"] = [
    (None if pd.isna(row.product_id) or row.product_id not in price_by_id
     else int(round(row.quantity * price_by_id[row.product_id] * 100)))
    for row in ordr.itertuples()
]
paid_per_order = (pay.assign(paid_paise=(pay["paid_amount"] * 100)
                             .round().astype(int))
                  .groupby("order_id")["paid_paise"].sum())
ordr["paid_paise"] = ordr["order_id"].map(paid_per_order)
ordr["has_payment"] = ordr["paid_paise"].notna()
ordr["paid_paise"] = ordr["paid_paise"].fillna(0).astype(int)
ordr["category"] = ordr["product_id"].map(cat_by_id)
ordr["city"] = ordr["customer_id"].map(city_by_id)
ordr["customer_name"] = ordr["customer_id"].map(name_by_id)

# each order's payment method: split payments always share one method
method_per_order = pay.drop_duplicates("order_id").set_index("order_id")[
    "payment_method"]
ordr["payment_method"] = ordr["order_id"].map(method_per_order)

# payments joined to their order, for timing (orphans drop out)
pay_j = pay.merge(ordr[["order_id", "order_date"]], on="order_id",
                  how="inner")
pay_j["days_to_pay"] = (pay_j["payment_date"] - pay_j["order_date"]).dt.days

n_cust, n_prod, n_ord, n_pay = len(cust), len(prod), len(ordr), len(pay)
with_cust = ordr["customer_id"].notna().sum()
with_prod = ordr["product_id"].isin(price_by_id).sum()
with_pay = ordr["has_payment"].sum()
no_pay = (~ordr["has_payment"]).sum()
orphan_pay = len(pay) - pay["order_id"].isin(ordr["order_id"]).sum()
no_cust = ordr["customer_id"].isna().sum()
unknown_prod = (~ordr["product_id"].isin(price_by_id)).sum()
print("Q1  Overview: %d customers, %d products, %d orders, %d payments; "
      "%d orders have a customer, %d have a known product, %d have a "
      "payment; %d orders have no payment; %d orphan payments (no "
      "order); %d orders have no customer, %d have an unknown product"
      % (n_cust, n_prod, n_ord, n_pay, with_cust, with_prod, with_pay,
         no_pay, orphan_pay, no_cust, unknown_prod))

# ---- Q2: billed vs collected, by payment method ----
methods = ["UPI", "Card", "COD", "Wallet", "NetBanking"]
q2_rows = []
for m in methods:
    pm = pay[pay["payment_method"] == m]
    billed = ordr.loc[ordr["payment_method"] == m,
                      "billed_paise"].sum()
    paid = int((pm["paid_amount"] * 100).round().sum())
    rate = (100.0 * paid / billed) if billed else 0.0
    q2_rows.append((m, len(pm), billed, paid, rate))
    print("Q2  %s: %d payments, billed Rs. %s, paid Rs. %s, "
          "collection %.2f%%"
          % (m, len(pm), format(billed / 100.0, ",.2f"),
             format(paid / 100.0, ",.2f"), rate))

# ---- Q3: top categories and cities by paid revenue ----
cat_paid = (ordr.dropna(subset=["category"])
            .groupby("category")["paid_paise"].sum()
            .rename_axis("category").reset_index()
            .sort_values(["paid_paise", "category"],
                         ascending=[False, True]).head(5)
            .set_index("category")["paid_paise"])
print("Q3  Top categories by paid revenue:")
for cat, val in cat_paid.items():
    print("Q3b %s: Rs. %s" % (cat, format(val / 100.0, ",.2f")))
city_paid = (ordr.dropna(subset=["city"])
             .groupby("city")["paid_paise"].sum()
             .rename_axis("city").reset_index()
             .sort_values(["paid_paise", "city"],
                          ascending=[False, True]).head(5)
             .set_index("city")["paid_paise"])
print("Q3  Top cities by paid revenue:")
for city, val in city_paid.items():
    print("Q3c %s: Rs. %s" % (city, format(val / 100.0, ",.2f")))

# ---- Q4: money stuck in unpaid / half-paid / overpaid orders ----
known = ordr[ordr["billed_paise"].notna()].copy()
known["billed_paise"] = known["billed_paise"].astype(int)
nopay_rows = known[~known["has_payment"]]
partial = known[(known["has_payment"]) & (known["paid_paise"] > 0)
                & (known["paid_paise"] < known["billed_paise"])]
over = known[known["paid_paise"] > known["billed_paise"]]
zero = known[(known["has_payment"]) & (known["paid_paise"] == 0)]
print("Q4  Unpaid: %d orders with no payment worth Rs. %s; partial: "
      "%d orders, shortfall Rs. %s; overpaid: %d orders, excess "
      "Rs. %s; zero-paid: %d orders with a payment row but Rs. 0 "
      "received"
      % (len(nopay_rows),
         format(nopay_rows["billed_paise"].sum() / 100.0, ",.2f"),
         len(partial),
         format((partial["billed_paise"]
                 - partial["paid_paise"]).sum() / 100.0, ",.2f"),
         len(over),
         format((over["paid_paise"]
                 - over["billed_paise"]).sum() / 100.0, ",.2f"),
         len(zero)))

# ---- Q5: customers ----
cust_paid = (ordr.dropna(subset=["customer_id"])
             .groupby(["customer_id", "customer_name", "city"])
             ["paid_paise"].sum().reset_index()
             .sort_values(["paid_paise", "customer_id"],
                          ascending=[False, True]).head(5)
             .set_index(["customer_id", "customer_name", "city"])
             ["paid_paise"])
print("Q5  Top customers by paid revenue:")
for (cid, name, city), val in cust_paid.items():
    print("Q5b %s (%s, %s): Rs. %s" % (name, cid, city, format(val / 100.0, ",.2f")))
ordered_ids = set(ordr["customer_id"].dropna())
never_ordered = len(set(cust["customer_id"]) - ordered_ids)
paid_by_cust = ordr.groupby("customer_id")["paid_paise"].sum()
ordered_no_pay = sum(1 for cid in ordered_ids
                     if paid_by_cust.get(cid, 0) == 0)
print("Q5c Customers who never ordered: %d; customers who ordered but "
      "paid nothing: %d" % (never_ordered, ordered_no_pay))

# ---- Q6: payment timing ----
print("Q6  Avg days from order to payment, by method:")
for m in methods:
    days = pay_j.loc[pay_j["payment_method"] == m, "days_to_pay"]
    print("Q6b %s: %.2f days" % (m, days.mean()))
n_matched = len(pay_j)
same_day = (pay_j["days_to_pay"] == 0).sum()
within_7 = ((pay_j["days_to_pay"] >= 1)
            & (pay_j["days_to_pay"] <= 7)).sum()
after_7 = (pay_j["days_to_pay"] > 7).sum()
print("Q6c Paid same day %.2f%%, within 7 days %.2f%%, after 7 days "
      "%.2f%% (of %d matched payments)"
      % (100.0 * same_day / n_matched, 100.0 * within_7 / n_matched,
         100.0 * after_7 / n_matched, n_matched))

# ---- Chart: billed vs collected by payment method ----
labels = [r[0] for r in q2_rows]
billed_lakh = [r[2] / 100000.0 for r in q2_rows]
paid_lakh = [r[3] / 100000.0 for r in q2_rows]
fig, ax = plt.subplots(figsize=(8, 4.5))
x = range(len(labels))
w = 0.36
b1 = ax.bar([i - w / 2 for i in x], billed_lakh, w, label="Billed",
            color="#2e86c1")
b2 = ax.bar([i + w / 2 for i in x], paid_lakh, w, label="Collected",
            color="#27ae60")
for bars in (b1, b2):
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.15,
                "%.2f" % bar.get_height(), ha="center", va="bottom",
                fontsize=9)
ax.set_xticks(list(x))
ax.set_xticklabels(labels)
ax.set_ylabel("Rs. lakh")
ax.set_title("Billed vs collected, by payment method (1,500 orders)")
ax.set_ylim(0, max(billed_lakh) * 1.18)
ax.legend()
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("chart.svg", format="svg")
print("Chart saved to chart.svg")
