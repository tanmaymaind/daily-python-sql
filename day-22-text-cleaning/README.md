# Day 22 — Text Cleaning (advanced): How Dirty Is My Customer List, Really?

My shop's customer list has 2,000 rows, but the same person shows up
as 'RAHUL SHARMA', 'Mr. Rahul  Sharma' and 'rahul sharma' — with
phones like '+91 98765 43210' and '09876543210' — so how dirty is the
list, and how many real, contactable customers do I actually have
after cleaning it?

## Dataset

`data/customers.csv` — 2,000 rows, 6 columns (`customer_id`, `name`,
`phone`, `email`, `city`, `signup_date`). Customers of an Indian
general store. Synthetic practice data (generated with Python, seed
22) — no real shop's data, so it is labelled honestly as synthetic.

The mess was put in on purpose: mixed-case names, titles (Mr./Mrs./
Ms./Dr./Shri), extra spaces, phones in 6 different formats plus
wrong-length and letter-filled ones, city nicknames (Bombay, Poona,
NGP, Aurangabad...), emails in upper case or broken, and 60
near-duplicate rows (same person, messy formatting). 33 names, 50
phones, 69 emails and 51 cities are missing outright.

## Questions & results

| # | Question | Answer |
|---|----------|--------|
| Q1 | Overview | **2,000 rows; missing name 33, phone 50, email 69, city 51. 1,548 rows (77.40%) have at least one problem** |
| Q2 | Names | **630 names changed by cleaning, 160 titles removed. 1,677 distinct raw names vs 1,402 distinct clean names** |
| Q3 | Phones | **1,122 valid as-is, 557 fixable, 271 invalid, 50 missing. 1,679 valid after cleaning** |
| Q4 | Cities | **562 rows changed by standardisation, 51 missing. 99 distinct raw spellings vs 20 distinct clean cities** |
| Q5 | Duplicates | **2,000 rows collapse into 1,940 unique customers — 60 duplicate rows; largest group is 2 rows for one customer** |
| Q6 | Cleanliness | **466 rows (23.30%) were fully clean before, 1,564 rows (78.20%) are fully clean after; 29 rows (1.45%) are still unusable (no valid phone and no valid email)** |

### Top 5 cities after cleaning

| City | Customers |
|------|-----------|
| Mumbai | 433 |
| Pune | 318 |
| Nagpur | 186 |
| Nashik | 158 |
| Chhatrapati Sambhajinagar | 154 |

### Dirty values per field, before vs after cleaning

| Field | Dirty before | Dirty after |
|-------|-------------|-------------|
| Name | 663 | 33 |
| Phone | 878 | 321 |
| City | 613 | 51 |
| Email | 379 | 128 |

## What I found

- Only 23.30% of the rows were fully clean to start with, but cleaning fixed most of it — 78.20% are fully clean after, and the list shrank from 2,000 rows to 1,940 real customers (60 duplicates). Before spending money on SMS or WhatsApp campaigns, clean first: on the raw list, about 1 row in 4 would have gone to a wrong, duplicate or unusable number.
- Phones are the weakest field: 271 invalid + 50 missing = 321 rows (16%) have no usable phone even after cleaning, and 29 rows have neither a valid phone nor a valid email — those 29 customers cannot be contacted at all. The easy win was reformatting: 557 numbers were rescued just by stripping '+91', a leading 0, spaces and dashes.
- City nicknames were hiding the real picture: 99 spellings collapsed into 20 real cities — Mumbai alone was written 5 ways (Mumbai, Bombay, Mum, BOM, Mumbay). Any city-wise report run on the raw data would have split Mumbai's 433 customers across 5 fake cities.

## Chart

![Dirty values per field, before vs after cleaning](chart.svg)

*Grouped bar chart: rows with a problem in each field, before cleaning (red) vs after cleaning (green). What matters: cleaning cuts the dirt by more than half in every field, but phones stay the dirtiest — 321 rows still have no usable phone, because a wrong-length or letter-filled number cannot be fixed by formatting.*

## Python vs SQL approach

| Step | Python (pandas) | SQL (SQLite) |
|------|-----------------|--------------|
| Collapse spaces + trim | `" ".join(raw.split())` | `TRIM` + nested `REPLACE(x, '  ', ' ')` |
| Split a name into words | `s.split(" ")` | `INSTR` / `SUBSTR` (names have at most 3 words) |
| Drop a leading title | first word in `{"mr.", "mrs.", ...}` | `LOWER(w1) IN ('mr.', 'mr', 'mrs.', ...)` then shift the words |
| Title Case one word | `w[:1].upper() + w[1:].lower()` | `UPPER(SUBSTR(w,1,1)) \|\| LOWER(SUBSTR(w,2))` |
| Phone to digits | `re.sub(r"[^0-9]", "", s)` | `REPLACE` chain over `' '`, `'-'`, `'+'`, `'('`, `')'` |
| Phone has letters? | `any(c.isalpha() for c in s)` | `phone_s GLOB '*[A-Za-z]*'` |
| Phone usable? | 10 digits, or 11 starting with 0, or 12 starting with 91 | same three `LENGTH` / `SUBSTR` checks |
| City standardisation | dict lookup on the lower-cased city | `CASE WHEN LOWER(city_s) IN (...) THEN 'Mumbai' ...` |
| Email valid? | text before `@`, a `.` after it, no space inside | `INSTR(email,'@') > 1` + `INSTR(SUBSTR(...), '.') > 0` + no space |
| Duplicates | clean name + clean phone (email as backup) as one key | `COALESCE(clean_name,'') \|\| '\|' \|\| COALESCE(clean_phone, clean_email, 'ROW-' \|\| customer_id)` |

## What I learned

- SQLite has no Title Case and no regex, so I had to split names into words with INSTR/SUBSTR and capitalise each word by hand — it felt long, but it made me understand what pandas is doing quietly when I call `.str.title()`.
- My first duplicate check caught only 55 of the 60 planted duplicates: the duplicate rows had re-formatted an invalid phone into a valid-looking one, so their clean phone no longer matched the original. The fix was in the data, not the query — a duplicate must keep the same underlying number, only its formatting may change.
- Python and SQL agreed on every number, including the 60 duplicates — because both used the exact same dedupe key (clean name + clean phone, email as backup), and rows with no usable contact at all are never merged.

## Tools

Python (pandas) + SQL (SQLite), answers matched.
