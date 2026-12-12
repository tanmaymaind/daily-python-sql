"""Day 25 — A/B Test basics (Python / pandas).

Business question: we showed half our visitors the old checkout page
(Group A) and half a new one (Group B) in November 2026 — did the
new page really get more people to order, or could the difference
just be luck?

Dataset: data/experiment_users.csv (synthetic practice data, seed
25): 4,070 rows (user_id, visit_date, city, device, group_assigned,
converted, order_amount). The mess was put in on purpose: 25 exact
duplicate rows, 15 rows with a blank / "C" group, 10 rows with a
blank converted flag, 8 rows marked converted with a blank or
negative amount, 12 rows marked not converted but carrying an
amount, and 5 group labels written as " a " / " b " (fixable by
trimming and upper-casing). A clean row is the first row per
user_id, group A or B after trim/upper, converted 0 or 1, amount
> 0 when converted = 1, and no amount when converted = 0. That
leaves 4,000 clean users. Same 6 business questions as queries.sql
— answers must match the SQL run.

The significance check is a two-proportion z-test done by hand
(no scipy): pooled rate -> standard error -> z -> p-value, plus a
95% confidence interval for the difference using the unpooled
standard error. Money is counted in paise (integers) in both
scripts, so a rupee never splits into fractions.
"""
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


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


raw = pd.read_csv("data/experiment_users.csv", dtype=str,
                  keep_default_na=False)
df = raw.drop_duplicates("user_id", keep="first").copy()
df["grp"] = df["group_assigned"].str.strip().str.upper()
df["amount"] = pd.to_numeric(df["order_amount"], errors="coerce")
clean = df[
    df["grp"].isin(["A", "B"])
    & df["converted"].isin(["0", "1"])
    & ~((df["converted"] == "1") & ~(df["amount"] > 0))
    & ~((df["converted"] == "0") & (df["amount"] > 0))
].copy()
clean["converted"] = clean["converted"].astype(int)
clean["amount_paise"] = (clean["amount"].fillna(0) * 100).round().astype(int)

stats = {}
for grp in ["A", "B"]:
    g = clean[clean["grp"] == grp]
    stats[grp] = {
        "n": len(g),
        "conv": int(g["converted"].sum()),
        "paise": int(g["amount_paise"].sum()),
    }
    stats[grp]["rate"] = stats[grp]["conv"] / stats[grp]["n"]

a, b = stats["A"], stats["B"]
print(f"Q1 Groups: {len(raw)} rows, {len(clean)} clean users; "
      f"Group A (old page): {a['n']} users, {a['conv']} ordered "
      f"({pct(a['conv'], a['n'])}%); Group B (new page): {b['n']} "
      f"users, {b['conv']} ordered ({pct(b['conv'], b['n'])}%)")

diff_pp = (b["rate"] - a["rate"]) * 100
lift = (b["rate"] / a["rate"] - 1) * 100
print(f"Q2 Difference: B converts {diff_pp:.2f} percentage points "
      f"higher than A, a relative lift of {lift:.2f}%")

# ---- two-proportion z-test, by hand ----
pooled = (a["conv"] + b["conv"]) / (a["n"] + b["n"])
se_pooled = math.sqrt(pooled * (1 - pooled) * (1 / a["n"] + 1 / b["n"]))
z = (b["rate"] - a["rate"]) / se_pooled
p_value = 2 * (1 - 0.5 * (1 + math.erf(abs(z) / math.sqrt(2))))
se_diff = math.sqrt(a["rate"] * (1 - a["rate"]) / a["n"]
                    + b["rate"] * (1 - b["rate"]) / b["n"])
ci_low = diff_pp - 1.96 * se_diff * 100
ci_high = diff_pp + 1.96 * se_diff * 100
verdict = ("significant at the 5% level" if p_value < 0.05
           else "not significant at the 5% level")
print(f"Q3 Is it real: z = {z:.2f}, p-value = {p_value:.4f} "
      f"({verdict}); 95% confidence interval for the difference: "
      f"{ci_low:.2f} to {ci_high:.2f} percentage points")

rev = {}
for grp in ["A", "B"]:
    s = stats[grp]
    rev[grp] = (int(s["paise"] / s["n"] + 0.5),
                int(s["paise"] / s["conv"] + 0.5))
print(f"Q4 Money: revenue per visitor A {rs(rev['A'][0])} vs "
      f"B {rs(rev['B'][0])}; average order value A {rs(rev['A'][1])} "
      f"vs B {rs(rev['B'][1])}; total revenue A {rs(a['paise'])} "
      f"vs B {rs(b['paise'])}")


def segment(column):
    parts = []
    for value in sorted(clean[column].unique()):
        cells = []
        for grp in ["A", "B"]:
            g = clean[(clean[column] == value) & (clean["grp"] == grp)]
            cells.append(f"{grp} {int(g['converted'].sum())}/{len(g)} "
                         f"({pct(int(g['converted'].sum()), len(g))}%)")
        parts.append(f"{value}: " + ", ".join(cells))
    return "; ".join(parts)


print("Q5 By device: " + segment("device"))
print("Q6 By city: " + segment("city"))

# ---- chart: conversion rate per group with 95% CI error bars ----
rates, errors = [], []
for grp in ["A", "B"]:
    s = stats[grp]
    rates.append(s["rate"] * 100)
    errors.append(1.96 * math.sqrt(s["rate"] * (1 - s["rate"])
                                   / s["n"]) * 100)
fig, ax = plt.subplots(figsize=(7, 4.5))
bars = ax.bar(["A\nold checkout", "B\nnew checkout"], rates,
              yerr=errors, capsize=8,
              color=["#9e9e9e", "#2e7d32"])
for bar, grp, rate in zip(bars, ["A", "B"], rates):
    s = stats[grp]
    ax.text(bar.get_x() + bar.get_width() / 2,
            rate + errors[["A", "B"].index(grp)] + 0.4,
            f"{rate:.2f}%\n{s['conv']} of {s['n']}",
            ha="center", fontsize=10)
ax.set_ylabel("Conversion rate (%)")
ax.set_title("Conversion rate by group, Nov 2026\n"
             "(whiskers = 95% confidence interval)")
ax.set_ylim(0, max(rates) * 1.35)
fig.tight_layout()
fig.savefig("chart.svg", format="svg")
print("Chart saved to chart.svg")
