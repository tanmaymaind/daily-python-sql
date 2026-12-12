# Day 25 — A/B Test Basics: Is the New Checkout Really Better?

We showed half our visitors the old checkout page (Group A) and
half a new one (Group B) in November 2026 — did the new page
really get more people to order, or could the difference just
be luck?

## Dataset

`data/experiment_users.csv` — visitors of an Indian online store
(synthetic practice data, generated with Python, seed 25):

| File | Rows | Columns |
|------|------|---------|
| `experiment_users.csv` | 4,070 | `user_id`, `visit_date`, `city`, `device`, `group_assigned`, `converted`, `order_amount` |

The mess was put in on purpose: 25 exact duplicate rows, 15 rows
with a blank / "C" group, 10 rows with a blank `converted` flag,
8 rows marked converted with a blank or negative amount, 12 rows
marked not converted but carrying an amount, and 5 group labels
written as `" a "` / `" b "` (fixable by trimming and
upper-casing). A clean row is the first row per `user_id`, group
A or B after trim/upper, `converted` 0 or 1, amount > 0 when
converted = 1, and no amount when converted = 0 — that leaves
4,000 clean users.

## Questions & results

| # | Question | Answer |
|---|----------|--------|
| Q1 | How many in each group, and how many ordered? | **Group A: 1,996 users, 256 ordered (12.83%). Group B: 2,004 users, 297 ordered (14.82%)** |
| Q2 | How big is the difference? | **B converts 1.99 percentage points higher — a relative lift of 15.55%** |
| Q3 | Could it just be luck? (two-proportion z-test) | **z = 1.83, p-value = 0.0676 — not significant at the 5% level. 95% confidence interval for the difference: −0.14 to +4.13 percentage points** |
| Q4 | What about money? | **Revenue per visitor: A Rs. 133.66 vs B Rs. 148.96. Average order value: A Rs. 1,042.15 vs B Rs. 1,005.09. Total revenue: A Rs. 2,66,789.91 vs B Rs. 2,98,512.64** |
| Q5 | Does it hold on mobile and desktop? | **Desktop: A 110/693 (15.87%), B 121/650 (18.62%). Mobile: A 146/1,303 (11.20%), B 176/1,354 (13.00%) — B is ahead on both** |
| Q6 | Does it hold in every city? | **B is ahead in 7 of 8 cities (Delhi +4.49 points is the biggest gap); only Bengaluru goes the other way, A 14.49% vs B 12.91%** |

## What I found

- B looks better — 14.82% vs 12.83%, a 15.55% relative lift —
  but the test says "not proven yet": p = 0.0676 is above the
  usual 0.05 line, and the 95% confidence interval (−0.14 to
  +4.13 points) still includes zero, meaning "no real
  difference" is possible. Shipping the new page to everyone
  today would be a coin-flip decision dressed up as data. The
  right move is to run the test longer: at the same rates,
  roughly 15% more visitors (about 600 more) would push z past
  1.96 — or accept B on other grounds (it does no harm), but
  honestly, not as a proven win.
- The money agrees with the direction, not the certainty.
  Revenue per visitor is higher in B (Rs. 148.96 vs Rs. 133.66)
  even though B's average order is slightly smaller
  (Rs. 1,005.09 vs Rs. 1,042.15) — B wins by getting more
  people to order at all, not by bigger baskets. If the lift
  is real, that is exactly the kind of win a checkout redesign
  should produce.
- The lift is not hiding in one segment: B is ahead on both
  mobile (+1.80 points) and desktop (+2.75 points), and in 7
  of 8 cities. That consistency makes the result more
  believable than the p-value alone — but city-level numbers
  are small (Bengaluru flips the other way), so I would not
  make city-wise decisions from this test.

![Conversion rate by group](chart.svg)

*Conversion rate for old (A) vs new (B) checkout, with 95%
confidence-interval whiskers: B's bar is higher, but the
whiskers overlap — the visual version of "promising, not
proven".*

## What I learned

The big lesson: a difference you can see is not always a
difference you can trust. I did the z-test by hand (pooled
rate → standard error → z → p-value) instead of importing
scipy, so I actually know what each step means now. In SQL I
hit a classic trap: a blank amount makes `amount > 0` return
NULL, and `NOT NULL` is still NULL, so my first clean-users
view silently dropped every non-converting user — SQL said
553 clean users, pandas said 4,000. Wrapping the check in
`COALESCE(..., 0)` fixed it, and then both answers matched
exactly. SQLite also has no `erf()`, so SQL computes z and
the interval and the runner turns z into the p-value.

**Tools:** Python (pandas) + SQL (SQLite), answers matched.
