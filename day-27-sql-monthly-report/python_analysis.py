"""Day 27 - SQL Report: one monthly report a manager can be sent.

Business question: my manager wants one clean monthly report for
2026 - orders, customers, revenue, returns, growth - can I build
the whole table in one query instead of stitching numbers by hand?

This pandas version builds the same report table and answers the
same 6 questions as queries.sql. Money is counted in paise
(integers) so Python and SQL agree to the last paisa. Percentages
are rounded half-up to 2 decimals, the same way SQLite ROUND does.
"""
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

df = pd.read_csv("data/orders.csv")
print(f"Raw rows: {len(df)}")

# ---- cleaning: first row per order_id, amount present and > 0 ----
df = df.drop_duplicates(subset="order_id", keep="first")
df = df[df["order_amount"].notna() & (df["order_amount"] > 0)].copy()
df["amount_paise"] = (df["order_amount"] * 100).round().astype(int)
df["month"] = df["order_date"].str[:7]
print(f"Clean orders: {len(df)}")

# Cancelled orders never became sales, so the report counts only
# Delivered + Returned. Gross = both, net = Delivered only.
sales = df[df["status"].isin(["Delivered", "Returned"])].copy()
cancelled = df[df["status"] == "Cancelled"]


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
    return math.copysign(math.floor(abs(part) * 10000.0 / whole + 0.5) / 100.0, part)


# ---- Q1: the monthly report table (the manager's one table) ----
rows = []
for month, g in sales.groupby("month"):
    delivered = g[g["status"] == "Delivered"]
    returned = g[g["status"] == "Returned"]
    rows.append({
        "month": month,
        "orders": len(g),
        "customers": g["customer_id"].nunique(),
        "units": int(g["quantity"].sum()),
        "gross": int(g["amount_paise"].sum()),
        "returns_amt": int(returned["amount_paise"].sum()),
        "net": int(delivered["amount_paise"].sum()),
        "delivered_orders": len(delivered),
        "returned_orders": len(returned),
    })
rep = pd.DataFrame(rows)
rep["aov"] = [math.floor(n / d + 0.5)
              for n, d in zip(rep["net"], rep["delivered_orders"])]
rep["return_rate"] = [pct(r, o) for r, o in
                      zip(rep["returned_orders"], rep["orders"])]
moms_list = [None] + [pct(n - p, p)
                      for n, p in zip(rep["net"][1:], rep["net"][:-1])]
rep["mom"] = [0.0 if m is None else m for m in moms_list]
rep["cumulative"] = rep["net"].cumsum()
year_net = int(rep["net"].sum())
rep["share"] = [pct(n, year_net) for n in rep["net"]]

print("\nQ1: Monthly report 2026 (one table for the manager):")
print("    Month   | Orders | Cust | Units | Gross revenue | "
      "Returns | Net revenue | AOV | Return % | MoM % | "
      "Cumulative net | Share %")
for (_, r), mom_val in zip(rep.iterrows(), moms_list):
    mom = "   -  " if mom_val is None else f"{mom_val:+.2f}"
    print(f"    {r['month']} | {r['orders']:6d} | {r['customers']:4d} | "
          f"{r['units']:5d} | {rs(r['gross']):>15} | "
          f"{rs(r['returns_amt']):>13} | {rs(r['net']):>15} | "
          f"{rs(r['aov']):>11} | {r['return_rate']:6.2f} | {mom:>6} | "
          f"{rs(r['cumulative']):>16} | {r['share']:5.2f}")

# ---- Q2: best and worst month ----
best = rep.loc[rep["net"].idxmax()]
worst = rep.loc[rep["net"].idxmin()]
print(f"\nQ2: Best month {best['month']} net {rs(best['net'])}; "
      f"worst month {worst['month']} net {rs(worst['net'])} "
      f"(best is {best['net'] / worst['net']:.2f}x the worst, "
      f"gap {rs(best['net'] - worst['net'])})")

# ---- Q3: growth pattern ----
moms = rep["mom"].iloc[1:]
up = int((moms > 0).sum())
big_rise = rep.loc[moms.idxmax()]
big_fall = rep.loc[moms.idxmin()]
h1 = int(rep["net"][:6].sum())
h2 = int(rep["net"][6:].sum())
print(f"\nQ3: Net revenue grew in {up} of 11 months. Biggest rise "
      f"{big_rise['month']} ({big_rise['mom']:+.2f}%), biggest fall "
      f"{big_fall['month']} ({big_fall['mom']:+.2f}%). "
      f"H1 net {rs(h1)}, H2 net {rs(h2)} "
      f"({pct(h2 - h1, h1):+.2f}% vs H1)")

# ---- Q4: what returns cost ----
ret = sales[sales["status"] == "Returned"]
worst_ret = rep.loc[rep["return_rate"].idxmax()]
cat_ret = (sales.assign(is_ret=sales["status"] == "Returned")
           .groupby("category")["is_ret"].agg(["sum", "count"]))
cat_ret["rate"] = [pct(s, c) for s, c in zip(cat_ret["sum"], cat_ret["count"])]
worst_cat = cat_ret["rate"].idxmax()
print(f"\nQ4: {len(ret)} returned orders ({pct(len(ret), len(sales)):.2f}% "
      f"of orders) took back {rs(int(ret['amount_paise'].sum()))} "
      f"({pct(int(ret['amount_paise'].sum()), int(sales['amount_paise'].sum())):.2f}% "
      f"of gross). Worst month {worst_ret['month']} "
      f"({worst_ret['return_rate']:.2f}% returned); worst category "
      f"{worst_cat} ({cat_ret.loc[worst_cat, 'rate']:.2f}% of its orders)")

# ---- Q5: which category carries the year ----
delivered = sales[sales["status"] == "Delivered"]
by_cat = delivered.groupby("category")["amount_paise"].sum().sort_values(
    ascending=False)
top_cat = by_cat.index[0]
oct_del = delivered[delivered["month"] == best["month"]]
oct_cat = oct_del.groupby("category")["amount_paise"].sum()
print(f"\nQ5: Top category {top_cat} net {rs(int(by_cat.iloc[0]))} "
      f"({pct(int(by_cat.iloc[0]), year_net):.2f}% of the year's net). "
      f"In the best month ({best['month']}) {oct_cat.idxmax()} led with "
      f"{rs(int(oct_cat.max()))} "
      f"({pct(int(oct_cat.max()), int(best['net'])):.2f}% of that month)")

# ---- Q6: AOV and customer trend, and what was left out ----
q1_aov = math.floor(rep["net"][:3].sum() / rep["delivered_orders"][:3].sum() + 0.5)
q4_aov = math.floor(rep["net"][9:].sum() / rep["delivered_orders"][9:].sum() + 0.5)
jan_cust = int(rep["customers"].iloc[0])
dec_cust = int(rep["customers"].iloc[-1])
print(f"\nQ6: AOV Jan-Mar {rs(q1_aov)} vs Oct-Dec {rs(q4_aov)} "
      f"({pct(q4_aov - q1_aov, q1_aov):+.2f}%). Customers in a month: "
      f"Jan {jan_cust} -> Dec {dec_cust}. Left out of the report: "
      f"{len(cancelled)} cancelled orders worth "
      f"{rs(int(cancelled['amount_paise'].sum()))} - they never became sales")

# ---- chart: monthly net revenue bars + returns on top ----
fig, ax = plt.subplots(figsize=(10, 4.2))
months = [m[5:] for m in rep["month"]]
net_lakh = rep["net"] / 10000000
ret_lakh = rep["returns_amt"] / 10000000
ax.bar(months, net_lakh, color="#2e7d5b", label="Net revenue (delivered)")
ax.bar(months, ret_lakh, bottom=net_lakh, color="#c0392b", alpha=0.75,
       label="Returns (money taken back)")
for i, v in enumerate(net_lakh):
    ax.text(i, v + ret_lakh.iloc[i] + 0.15, f"{v:.1f}",
            ha="center", fontsize=8)
ax.set_xlabel("Month (2026)")
ax.set_ylabel("Revenue (Rs. lakh)")
ax.set_title(f"Monthly net revenue 2026 - best {best['month']} "
             f"({rs(best['net'])}), year net {rs(year_net)}")
ax.legend(fontsize=8)
ax.grid(axis="y", alpha=0.3)
fig.tight_layout()
fig.savefig("chart.svg", format="svg")
print("\nChart saved to chart.svg")
