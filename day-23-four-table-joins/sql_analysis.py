"""Day 23 — same 4-table JOIN questions as python_analysis.py, but
in SQL (SQLite).

Loads the four CSVs into an in-memory SQLite database and runs every
query from queries.sql, printing the same Q1-Q6 lines as the pandas
script. The answers must match the pandas run exactly.

The whole exercise is one view, `joined` (see queries.sql): one row
per order, with the customer, the product and the order's payments
LEFT JOINed in. Money is counted in paise (integers) in both scripts,
so a rupee never splits into fractions.
"""
import re
import sqlite3

import pandas as pd

METHODS = ["UPI", "Card", "COD", "Wallet", "NetBanking"]

cust = pd.read_csv("data/customers.csv", dtype=str, keep_default_na=False)
prod = pd.read_csv("data/products.csv", dtype=str, keep_default_na=False)
ordr = pd.read_csv("data/orders.csv", dtype=str, keep_default_na=False)
pay = pd.read_csv("data/payments.csv", dtype=str, keep_default_na=False)

con = sqlite3.connect(":memory:")
cust.to_sql("customers_raw", con, index=False)
prod.to_sql("products_raw", con, index=False)
ordr.to_sql("orders_raw", con, index=False)
pay.to_sql("payments_raw", con, index=False)

with open("queries.sql") as f:
    sql = f.read()

# Split into statements, keeping the "-- Qn" marker that precedes each
# question's SELECT so results can be printed in the same wording as
# the pandas script. Comment lines are stripped BEFORE splitting on
# ";", because comments may contain semicolons of their own.
clean_lines = []
statements = []
for ln in sql.splitlines():
    m = re.match(r"\s*--\s*(Q\d+[a-z]?)\b", ln)
    if m:
        # sentinel line: marks the next statement with its question
        clean_lines.append("__MARKER_%s__" % m.group(1))
    if ln.strip().startswith("--"):
        continue
    clean_lines.append(ln)
clean_sql = "\n".join(clean_lines)
pending_q = None
for stmt in clean_sql.split(";"):
    stmt = stmt.strip()
    if not stmt:
        continue
    m = re.match(r"__MARKER_(Q\d+[a-z]?)__\s*", stmt)
    if m:
        pending_q = m.group(1)
        stmt = stmt[m.end():].strip()
        if not stmt:
            continue
    statements.append((pending_q, stmt))
    pending_q = None

results = {}
for current_q, stmt in statements:
    cur = con.execute(stmt)
    if cur.description is None or current_q is None:
        continue
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    if current_q in ("Q2", "Q3b", "Q3c", "Q5b", "Q6b"):
        # multi-row answer: keep every row
        results[current_q] = [dict(zip(cols, r)) for r in rows]
    elif len(rows) == 1:
        results[current_q] = dict(zip(cols, rows[0]))


def rs(paise):
    """Paise (int) as a rupees string with commas, 2 decimals."""
    return format(paise / 100.0, ",.2f")


q1 = results["Q1"]
print("Q1  Overview: %d customers, %d products, %d orders, %d payments; "
      "%d orders have a customer, %d have a known product, %d have a "
      "payment; %d orders have no payment; %d orphan payments (no "
      "order); %d orders have no customer, %d have an unknown product"
      % (q1["n_customers"], q1["n_products"], q1["n_orders"],
         q1["n_payments"], q1["with_customer"], q1["with_product"],
         q1["with_payment"], q1["no_payment"], q1["orphan_payments"],
         q1["no_customer"], q1["unknown_product"]))

q2_by_method = {r["payment_method"]: r for r in results["Q2"]}
for m in METHODS:
    r = q2_by_method[m]
    rate = 100.0 * r["paid_paise"] / r["billed_paise"]
    print("Q2  %s: %d payments, billed Rs. %s, paid Rs. %s, "
          "collection %.2f%%"
          % (m, r["n_payments"], rs(r["billed_paise"]),
             rs(r["paid_paise"]), rate))

print("Q3  Top categories by paid revenue:")
for row in results["Q3b"]:
    print("Q3b %s: Rs. %s" % (row["category"], rs(row["paid_paise"])))
print("Q3  Top cities by paid revenue:")
for row in results["Q3c"]:
    print("Q3c %s: Rs. %s" % (row["city"], rs(row["paid_paise"])))

q4 = results["Q4"]
print("Q4  Unpaid: %d orders with no payment worth Rs. %s; partial: "
      "%d orders, shortfall Rs. %s; overpaid: %d orders, excess "
      "Rs. %s; zero-paid: %d orders with a payment row but Rs. 0 "
      "received"
      % (q4["nopay_count"], rs(q4["nopay_value_paise"]),
         q4["partial_count"], rs(q4["partial_shortfall_paise"]),
         q4["over_count"], rs(q4["over_excess_paise"]),
         q4["zero_count"]))

print("Q5  Top customers by paid revenue:")
for row in results["Q5b"]:
    print("Q5b %s (%s, %s): Rs. %s"
          % (row["customer_name"], row["customer_id"], row["city"],
             rs(row["paid_paise"])))
q5c = results["Q5c"]
print("Q5c Customers who never ordered: %d; customers who ordered but "
      "paid nothing: %d" % (q5c["never_ordered"], q5c["ordered_no_pay"]))

print("Q6  Avg days from order to payment, by method:")
q6b_by_method = {r["payment_method"]: r for r in results["Q6b"]}
for m in METHODS:
    print("Q6b %s: %.2f days" % (m, q6b_by_method[m]["avg_days"]))
q6c = results["Q6c"]
print("Q6c Paid same day %.2f%%, within 7 days %.2f%%, after 7 days "
      "%.2f%% (of %d matched payments)"
      % (q6c["pct_same_day"], q6c["pct_within_7"], q6c["pct_after_7"],
         q6c["n_matched"]))
