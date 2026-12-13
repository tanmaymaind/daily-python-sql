"""Day 26 - same outlier questions as python_analysis.py, in SQL.

Loads the CSV into an in-memory SQLite database and runs every
statement from queries.sql, printing the same Q1-Q6 lines as the
pandas script. The answers must match the pandas run exactly.
Money is counted in paise (integers) in both scripts.
"""
import sqlite3

import pandas as pd


def rs(paise):
    """Integer paise -> 'Rs. 12,34,567.89' (Indian digit grouping)."""
    rupees, p = divmod(int(round(paise)), 100)
    s = str(rupees)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts + [tail])
    return f"Rs. {s}.{p:02d}"


raw = pd.read_csv("data/orders.csv")
print(f"Raw rows: {len(raw)}")

con = sqlite3.connect(":memory:")
raw.to_sql("orders_raw", con, index=False)

with open("queries.sql") as f:
    statements = [s.strip() for s in f.read().split(";") if s.strip()]

results = []
for stmt in statements:
    cur = con.execute(stmt)
    if cur.description is not None:  # a SELECT, not CREATE VIEW
        results.append(cur.fetchall())

clean = con.execute("SELECT COUNT(*) FROM clean_orders").fetchone()[0]
print(f"Clean orders: {clean}")

q1, median, q3, iqr, lower, upper = results[0][0]
print(f"\nQ1: Q1 = {rs(q1)}, median = {rs(median)}, Q3 = {rs(q3)}, "
      f"IQR = {rs(iqr)}")
print(f"    Fences: below {rs(lower)} or above {rs(upper)} = outlier")

n, outliers, total, out_paise, high, low = results[1][0]
print(f"\nQ2: {outliers} outliers out of {n} orders "
      f"({outliers / n * 100:.2f}%), holding {rs(out_paise)} "
      f"({out_paise / total * 100:.2f}% of revenue)")
print(f"    High outliers: {high}, low outliers: {low}")

aov_all, aov_normal = results[2][0]
print(f"\nQ3: Average order value with outliers = {rs(aov_all)}, "
      f"without = {rs(aov_normal)} "
      f"(outliers inflate it by {(aov_all / aov_normal - 1) * 100:.2f}%)")
print(f"    Median order = {rs(median)} (the median barely moves - "
      f"that is why it is safer here)")

gen_n, gen_paise, sus_n, sus_claimed, sus_expected = results[3][0]
print(f"\nQ4: Of the {outliers} outliers, {gen_n} match "
      f"quantity x unit_price (genuine bulk orders, {rs(gen_paise)}) "
      f"and {sus_n} do not match (likely typing errors / test entries)")
print(f"    Suspect orders claim {rs(sus_claimed)} but quantity x "
      f"unit_price says {rs(sus_expected)} - revenue is overstated "
      f"by {rs(sus_claimed - sus_expected)}")

bad_n, claimed, expected, tiny, total2 = results[4][0]
print(f"\nQ5: {bad_n} orders in total do not match quantity x "
      f"unit_price. They claim {rs(claimed)} against an expected "
      f"{rs(expected)} - a net overstatement of {rs(claimed - expected)} "
      f"({(claimed - expected) / total2 * 100:.2f}% of reported revenue)")
print(f"    {tiny} of them are tiny orders under Rs. 10 that IQR "
      f"never flags, because the lower fence is negative")

print("\nQ6: Outliers by category (one global fence for all):")
for category, cat_out, cat_n in results[5]:
    print(f"    {category}: {cat_out}/{cat_n} "
          f"({cat_out / cat_n * 100:.2f}%)")

print("\n5 biggest flagged orders:")
for order_id, category, qty, unit, exp, billed, matches in results[6]:
    verdict = "genuine bulk" if matches else "SUSPECT - amount mismatch"
    print(f"    Order {order_id}: {category}, qty {qty} x {rs(unit)} "
          f"= {rs(exp)}, billed {rs(billed)} ({verdict})")
