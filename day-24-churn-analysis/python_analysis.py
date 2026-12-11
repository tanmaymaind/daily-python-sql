"""Day 24 — Churn: no order in 90 days = churn risk (Python / pandas).

Business question: as of 30 Nov 2026, how many of my customers have
not ordered in more than 90 days, how much past revenue do they
represent, and where (city, channel) is the risk worst — so I know
who to try to win back first?

Dataset: data/ (synthetic practice data, seed 24):
  customers.csv  810 rows (customer_id, name, city,
                 acquisition_channel, signup_date)
  orders.csv     2,828 rows (order_id, customer_id, order_date,
                 order_amount)
The mess was put in on purpose: 10 duplicate customer rows, 25 exact
duplicate orders, 15 orders with no customer, 12 orders for unknown
customer C9999, 10 orders with a zero / negative / blank amount and
8 orders dated after 30 Nov 2026. A clean order is the first row per
order_id, with a known customer, amount > 0 and date on or before
30 Nov 2026. Same 6 business questions as queries.sql — answers
must match the SQL run.

Status, counted from the customer's LAST clean order:
  Active   last order 0-90 days before 30 Nov 2026
  At risk  91-180 days
  Churned  more than 180 days
  Never ordered
Money is counted in paise (integers) in both scripts, so a rupee
never splits into fractions.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

AS_OF = pd.Timestamp("2026-11-30")
STATUSES = ["Active", "At risk", "Churned", "Never ordered"]


def rs(paise):
    """Integer paise -> 'Rs. 12,34,567.89' (Indian digit grouping)."""
    rupees, p = divmod(int(paise), 100)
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
    """Percentage rounded half-up to 2 decimals, same as the SQL."""
    if whole == 0:
        return "0.00"
    return f"{int(10000 * part / whole + 0.5) / 100:.2f}"


cust_raw = pd.read_csv("data/customers.csv", dtype=str, keep_default_na=False)
ord_raw = pd.read_csv("data/orders.csv", dtype=str, keep_default_na=False)

cust = cust_raw.drop_duplicates("customer_id", keep="first").copy()
ordr = ord_raw.drop_duplicates("order_id", keep="first").copy()
ordr["order_date"] = pd.to_datetime(ordr["order_date"])
ordr["amount"] = pd.to_numeric(ordr["order_amount"], errors="coerce")
clean = ordr[
    ordr["customer_id"].isin(set(cust["customer_id"]))
    & (ordr["amount"] > 0)
    & (ordr["order_date"] <= AS_OF)
].copy()
clean["amount_paise"] = (clean["amount"] * 100).round().astype(int)

# ---- one row per customer: orders, spend, last order, status ----
agg = clean.groupby("customer_id").agg(
    orders=("order_id", "count"),
    spend_paise=("amount_paise", "sum"),
    last_order=("order_date", "max"),
)
summary = cust.set_index("customer_id").join(agg)
summary["orders"] = summary["orders"].fillna(0).astype(int)
summary["spend_paise"] = summary["spend_paise"].fillna(0).astype(int)
summary["days_since"] = (AS_OF - summary["last_order"]).dt.days


def status(row):
    if row["orders"] == 0:
        return "Never ordered"
    if row["days_since"] <= 90:
        return "Active"
    if row["days_since"] <= 180:
        return "At risk"
    return "Churned"


summary["status"] = summary.apply(status, axis=1)
ordering = summary[summary["orders"] > 0]
total_paise = int(summary["spend_paise"].sum())
median_days = int(ordering["days_since"].median())

print(f"Q1 Overview: {len(cust_raw)} customer rows ({len(cust)} unique), "
      f"{len(ord_raw)} order rows, {len(clean)} clean orders; "
      f"{len(ordering)} customers ordered at least once, "
      f"{len(summary) - len(ordering)} never ordered; "
      f"total revenue {rs(total_paise)}; median days since last "
      f"order {median_days}")

by_status = summary.groupby("status").agg(
    customers=("name", "count"), spend=("spend_paise", "sum"))
q2 = []
for st in STATUSES:
    n = int(by_status.loc[st, "customers"]) if st in by_status.index else 0
    spend = int(by_status.loc[st, "spend"]) if st in by_status.index else 0
    q2.append(f"{st}: {n} customers ({pct(n, len(summary))}%), "
              f"past revenue {rs(spend)} ({pct(spend, total_paise)}%)")
print("Q2 Status breakdown: " + "; ".join(q2))

risk = summary[summary["status"].isin(["At risk", "Churned"])]
active = summary[summary["status"] == "Active"]
risk_paise = int(risk["spend_paise"].sum())
one_time_risk = int((risk["orders"] == 1).sum())
print(f"Q3 Revenue at risk: {len(risk)} customers "
      f"({pct(len(risk), len(ordering))}% of customers who ever "
      f"ordered) have not ordered in 90+ days; their past revenue "
      f"is {rs(risk_paise)} ({pct(risk_paise, total_paise)}% of all "
      f"revenue); average past spend {rs(int(risk_paise / len(risk) + 0.5))} "
      f"vs {rs(int(int(active['spend_paise'].sum()) / len(active) + 0.5))} for "
      f"active customers; {one_time_risk} of them ordered only once "
      f"({pct(one_time_risk, len(risk))}%)")


def risk_table(column):
    rows = []
    for value, grp in ordering.groupby(column):
        r = grp[grp["status"].isin(["At risk", "Churned"])]
        rows.append((value, len(grp), len(r),
                     pct(len(r), len(grp)), int(r["spend_paise"].sum())))
    rows.sort(key=lambda x: (-float(x[3]), x[0]))
    return "; ".join(
        f"{v}: {r} of {n} at risk/churned ({p}%), "
        f"past revenue {rs(s)}" for v, n, r, p, s in rows)


print("Q4 Risk by city: " + risk_table("city"))
print("Q5 Risk by acquisition channel: " + risk_table("acquisition_channel"))

top = (risk.sort_values(["spend_paise", "name"], ascending=[False, True])
       .head(5))
q6 = "; ".join(
    f"{row['name']} ({cid}, {row['city']}, {row['status'].lower()}, "
    f"{int(row['days_since'])} days since last order, "
    f"{int(row['orders'])} orders, {rs(row['spend_paise'])})"
    for cid, row in top.iterrows())
print("Q6 Top 5 win-back targets by past spend: " + q6)

# ---- chart: past revenue by status ----
spends = [int(by_status.loc[st, "spend"]) / 10000000
          if st in by_status.index else 0 for st in STATUSES]
counts = [int(by_status.loc[st, "customers"])
          if st in by_status.index else 0 for st in STATUSES]
fig, ax = plt.subplots(figsize=(8, 4.5))
bars = ax.bar(STATUSES, spends,
              color=["#2e7d32", "#ef6c00", "#c62828", "#9e9e9e"])
for bar, n, v in zip(bars, counts, spends):
    ax.text(bar.get_x() + bar.get_width() / 2, v + 0.15,
            f"{n} customers\nRs. {v:.2f} lakh",
            ha="center", fontsize=9)
ax.set_ylabel("Past revenue (Rs. lakh)")
ax.set_title("Past revenue by customer status (as of 30 Nov 2026)")
ax.set_ylim(0, max(spends) * 1.25)
fig.tight_layout()
fig.savefig("chart.svg", format="svg")
print("Chart saved to chart.svg")
