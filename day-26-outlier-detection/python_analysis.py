"""Day 26 - Outlier Detection with the IQR method (pandas).

Business question: a few orders in our store data look far too big
or far too small - are they real bulk orders, typing mistakes, or
fraud-like entries, and how much do they distort our revenue?

Money is counted in paise (integers) so Python and SQL agree to the
last paisa. Quartiles use the standard linear-interpolation method
(the pandas/numpy default); the SQL version rebuilds the same
formula by hand because SQLite has no percentile function.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

df = pd.read_csv("data/orders.csv")
print(f"Raw rows: {len(df)}")

# ---- cleaning: first row per order_id, amount present and > 0 ----
# Outliers are NOT removed here - finding them is the whole point.
df = df.drop_duplicates(subset="order_id", keep="first")
df = df[df["order_amount"].notna() & (df["order_amount"] > 0)].copy()
df["amount_paise"] = (df["order_amount"] * 100).round().astype(int)
df["unit_paise"] = (df["unit_price"] * 100).round().astype(int)
df["expected_paise"] = df["quantity"] * df["unit_paise"]
print(f"Clean orders: {len(df)}")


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


# ---- Q1: quartiles and IQR fences for order_amount ----
q1 = df["amount_paise"].quantile(0.25)
median = df["amount_paise"].quantile(0.50)
q3 = df["amount_paise"].quantile(0.75)
iqr = q3 - q1
lower = q1 - 1.5 * iqr
upper = q3 + 1.5 * iqr
print(f"\nQ1: Q1 = {rs(q1)}, median = {rs(median)}, Q3 = {rs(q3)}, "
      f"IQR = {rs(iqr)}")
print(f"    Fences: below {rs(lower)} or above {rs(upper)} = outlier")

# ---- Q2: how many outliers, and how much money sits in them? ----
df["is_outlier"] = (df["amount_paise"] < lower) | (df["amount_paise"] > upper)
out = df[df["is_outlier"]]
normal = df[~df["is_outlier"]]
total_paise = int(df["amount_paise"].sum())
out_paise = int(out["amount_paise"].sum())
print(f"\nQ2: {len(out)} outliers out of {len(df)} orders "
      f"({len(out) / len(df) * 100:.2f}%), holding {rs(out_paise)} "
      f"({out_paise / total_paise * 100:.2f}% of revenue)")
print(f"    High outliers: {int((df['amount_paise'] > upper).sum())}, "
      f"low outliers: {int((df['amount_paise'] < lower).sum())}")

# ---- Q3: how much do outliers distort the average order value? ----
aov_all = total_paise / len(df)
aov_normal = int(normal["amount_paise"].sum()) / len(normal)
print(f"\nQ3: Average order value with outliers = {rs(aov_all)}, "
      f"without = {rs(aov_normal)} "
      f"(outliers inflate it by {(aov_all / aov_normal - 1) * 100:.2f}%)")
print(f"    Median order = {rs(median)} (the median barely moves - "
      f"that is why it is safer here)")

# ---- Q4: real bulk orders vs likely mistakes ----
# A genuine order's amount equals quantity x unit_price. If a flagged
# order does not match, somebody typed the amount wrong (extra zero)
# or it is a test/fraud-like entry.
out = out.copy()
out["matches"] = out["amount_paise"] == out["expected_paise"]
genuine = out[out["matches"]]
suspect = out[~out["matches"]]
print(f"\nQ4: Of the {len(out)} outliers, {len(genuine)} match "
      f"quantity x unit_price (genuine bulk orders, "
      f"{rs(int(genuine['amount_paise'].sum()))}) and {len(suspect)} "
      f"do not match (likely typing errors / test entries)")
print(f"    Suspect orders claim {rs(int(suspect['amount_paise'].sum()))} "
      f"but quantity x unit_price says "
      f"{rs(int(suspect['expected_paise'].sum()))} - revenue is "
      f"overstated by "
      f"{rs(int(suspect['amount_paise'].sum() - suspect['expected_paise'].sum()))}")

# ---- Q5: what IQR misses - every amount that does not match ----
# The lower fence is negative, so tiny Rs. 1-9 test orders are never
# flagged. A direct cross-check (amount vs quantity x unit_price)
# catches all 30 bad rows, flagged or not.
df["matches"] = df["amount_paise"] == df["expected_paise"]
bad = df[~df["matches"]]
tiny = bad[bad["amount_paise"] < 1000]
print(f"\nQ5: {len(bad)} orders in total do not match quantity x "
      f"unit_price. They claim {rs(int(bad['amount_paise'].sum()))} "
      f"against an expected {rs(int(bad['expected_paise'].sum()))} - "
      f"a net overstatement of "
      f"{rs(int(bad['amount_paise'].sum() - bad['expected_paise'].sum()))} "
      f"({(bad['amount_paise'].sum() - bad['expected_paise'].sum()) / total_paise * 100:.2f}% "
      f"of reported revenue)")
print(f"    {len(tiny)} of them are tiny orders under Rs. 10 that IQR "
      f"never flags, because the lower fence is negative")

# ---- Q6: where do the flagged orders sit? ----
print("\nQ6: Outliers by category (one global fence for all):")
by_cat = (df.groupby("category")["is_outlier"]
            .agg(["sum", "count"]))
by_cat["pct"] = by_cat["sum"] / by_cat["count"] * 100
for cat, row in by_cat.sort_values("pct", ascending=False).iterrows():
    print(f"    {cat}: {int(row['sum'])}/{int(row['count'])} "
          f"({row['pct']:.2f}%)")

print("\n5 biggest flagged orders:")
top5 = out.nlargest(5, "amount_paise")
for _, r in top5.iterrows():
    verdict = "genuine bulk" if r["matches"] else "SUSPECT - amount mismatch"
    print(f"    Order {int(r['order_id'])}: {r['category']}, "
          f"qty {int(r['quantity'])} x {rs(r['unit_paise'])} = "
          f"{rs(r['expected_paise'])}, billed {rs(r['amount_paise'])} "
          f"({verdict})")

# ---- chart: box plot of order amounts (log scale) with fences ----
fig, ax = plt.subplots(figsize=(9, 3.6))
amounts_rs = df["amount_paise"] / 100
ax.boxplot(amounts_rs, vert=False, patch_artist=True,
           boxprops=dict(facecolor="#cfe3f5"),
           medianprops=dict(color="#c0392b", linewidth=2),
           flierprops=dict(marker="o", markersize=3,
                           markerfacecolor="#c0392b",
                           markeredgecolor="#c0392b", alpha=0.6))
ax.set_xscale("log")
ax.axvline(upper / 100, color="#c0392b", linestyle="--", linewidth=1.2,
           label=f"Upper fence {rs(upper)}")
ax.set_xlabel("Order amount (Rs., log scale)")
ax.set_yticks([])
ax.set_title(f"Order amounts: {len(out)} IQR outliers "
             f"({len(out) / len(df) * 100:.2f}% of orders, "
             f"{out_paise / total_paise * 100:.2f}% of revenue)")
ax.legend(loc="lower right", fontsize=8)
ax.grid(axis="x", alpha=0.3)
fig.tight_layout()
fig.savefig("chart.svg", format="svg")
print("\nChart saved to chart.svg")
