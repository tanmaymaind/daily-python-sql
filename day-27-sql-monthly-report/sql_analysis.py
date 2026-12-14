"""Day 27 - same monthly report questions as python_analysis.py, in SQL.

Loads the CSV into an in-memory SQLite database and runs every
statement from queries.sql, printing the same Q1-Q6 lines as the
pandas script. The answers must match the pandas run exactly.
Money is counted in paise (integers) in both scripts.
"""
import math
import sqlite3

import pandas as pd


def rs(paise):
    """Integer paise -> 'Rs. 12,34,567.89' (Indian digit grouping)."""
    rupees, p = divmod(int(math.floor(paise + 0.5)), 100)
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


def pct(part, whole):
    """Percentage rounded half-up to 2 decimals, like SQLite ROUND."""
    return math.copysign(
        math.floor(abs(part) * 10000.0 / whole + 0.5) / 100.0, part)


raw = pd.read_csv("data/orders.csv")
print(f"Raw rows: {len(raw)}")

con = sqlite3.connect(":memory:")
raw.to_sql("orders_raw", con, index=False)

with open("queries.sql") as f:
    statements = [s.strip() for s in f.read().split(";") if s.strip()]

results = []
for stmt in statements:
    cur = con.execute(stmt)
    if cur.description is not None:  # a SELECT, not CREATE VIEW/TABLE
        results.append(cur.fetchall())

clean = con.execute("SELECT COUNT(*) FROM clean_orders").fetchone()[0]
print(f"Clean orders: {clean}")

print("\nQ1: Monthly report 2026 (one table for the manager):")
print("    Month   | Orders | Cust | Units | Gross revenue | "
      "Returns | Net revenue | AOV | Return % | MoM % | "
      "Cumulative net | Share %")
for (month, orders, customers, units, gross, returns_amt, net,
     aov, return_rate, mom_pct, cumulative, share_pct) in results[0]:
    mom = "   -  " if mom_pct is None else f"{mom_pct:+.2f}"
    print(f"    {month} | {orders:6d} | {customers:4d} | "
          f"{units:5d} | {rs(gross):>15} | "
          f"{rs(returns_amt):>13} | {rs(net):>15} | "
          f"{rs(aov):>11} | {return_rate:6.2f} | {mom:>6} | "
          f"{rs(cumulative):>16} | {share_pct:5.2f}")

best_month, best_net, worst_month, worst_net = results[1][0]
print(f"\nQ2: Best month {best_month} net {rs(best_net)}; "
      f"worst month {worst_month} net {rs(worst_net)} "
      f"(best is {best_net / worst_net:.2f}x the worst, "
      f"gap {rs(best_net - worst_net)})")

up, rise_month, rise, fall_month, fall, h1, h2 = results[2][0]
print(f"\nQ3: Net revenue grew in {up} of 11 months. Biggest rise "
      f"{rise_month} ({rise:+.2f}%), biggest fall "
      f"{fall_month} ({fall:+.2f}%). "
      f"H1 net {rs(h1)}, H2 net {rs(h2)} "
      f"({pct(h2 - h1, h1):+.2f}% vs H1)")

(ret_n, orders_n, ret_amt, gross_total, worst_ret_month,
 worst_ret_rate, worst_cat, worst_cat_rate) = results[3][0]
print(f"\nQ4: {ret_n} returned orders ({pct(ret_n, orders_n):.2f}% "
      f"of orders) took back {rs(ret_amt)} "
      f"({pct(ret_amt, gross_total):.2f}% "
      f"of gross). Worst month {worst_ret_month} "
      f"({worst_ret_rate:.2f}% returned); worst category "
      f"{worst_cat} ({worst_cat_rate:.2f}% of its orders)")

(top_cat, top_amt, year_net, best_m, best_cat, best_cat_amt,
 best_net2) = results[4][0]
print(f"\nQ5: Top category {top_cat} net {rs(top_amt)} "
      f"({pct(top_amt, year_net):.2f}% of the year's net). "
      f"In the best month ({best_m}) {best_cat} led with "
      f"{rs(best_cat_amt)} "
      f"({pct(best_cat_amt, best_net2):.2f}% of that month)")

q1_aov, q4_aov, jan_cust, dec_cust, canc_n, canc_amt = results[5][0]
print(f"\nQ6: AOV Jan-Mar {rs(q1_aov)} vs Oct-Dec {rs(q4_aov)} "
      f"({pct(q4_aov - q1_aov, q1_aov):+.2f}%). Customers in a month: "
      f"Jan {jan_cust} -> Dec {dec_cust}. Left out of the report: "
      f"{canc_n} cancelled orders worth "
      f"{rs(canc_amt)} - they never became sales")
