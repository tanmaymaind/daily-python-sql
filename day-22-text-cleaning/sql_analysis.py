"""Day 22 — same text-cleaning questions as python_analysis.py, but
in SQL (SQLite).

Loads data/customers.csv into an in-memory SQLite database and runs
every query from queries.sql, printing the same Q1-Q6 lines as the
pandas script. The answers must match the pandas run exactly.

Cleaning is done inside queries.sql with the `cleaned` view — same
rules as the Python script. SQLite has no regex and no Title Case, so
the view builds the cleaning from small pieces: TRIM + nested REPLACE
collapses spaces, INSTR/SUBSTR splits a value into words (names have
at most 3 words), UPPER(SUBSTR(w,1,1)) || LOWER(SUBSTR(w,2))
capitalises one word, and a CASE list maps city nicknames
(Bombay/Mum/BOM -> Mumbai, Poona -> Pune, NGP -> Nagpur...) to one
canonical name. Phones are stripped to digits with a REPLACE chain;
letters are caught with GLOB '*[A-Za-z]*'.
"""
import re
import sqlite3

import pandas as pd

df = pd.read_csv("data/customers.csv", dtype=str, keep_default_na=False)
con = sqlite3.connect(":memory:")
df.to_sql("customers_raw", con, index=False)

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
    if current_q == "Q4b":
        # multi-row answer: keep every row
        results[current_q] = [dict(zip(cols, r)) for r in rows]
    elif len(rows) == 1:
        results[current_q] = dict(zip(cols, rows[0]))

q1 = results["Q1"]
print("Q1  Overview: %d rows; missing name %d, phone %d, email %d, city "
      "%d; %d rows (%.2f%%) have at least one problem"
      % (q1["total_rows"], q1["missing_name"], q1["missing_phone"],
         q1["missing_email"], q1["missing_city"],
         q1["rows_with_problem"], q1["pct_with_problem"]))

q2 = results["Q2"]
print("Q2  Names: %d names changed by cleaning, %d titles removed; "
      "%d distinct raw names vs %d distinct clean names"
      % (q2["names_changed"], q2["titles_removed"],
         q2["distinct_raw_names"], q2["distinct_clean_names"]))

q3 = results["Q3"]
print("Q3  Phones: %d valid as-is, %d fixable, %d invalid, %d missing; "
      "%d valid after cleaning"
      % (q3["valid_asis"], q3["fixable"], q3["invalid"], q3["missing"],
         q3["valid_after"]))

q4 = results["Q4"]
print("Q4  Cities: %d rows changed by standardisation, %d missing; "
      "%d distinct raw spellings vs %d distinct clean cities"
      % (q4["cities_changed"], q4["missing_city"],
         q4["distinct_raw_cities"], q4["distinct_clean_cities"]))
for row in results["Q4b"]:
    print("Q4b %s: %d customers" % (row["city"], row["customers"]))

q5 = results["Q5"]
print("Q5  Duplicates: %d rows collapse into %d unique customers, so "
      "%d duplicate rows; largest group is %d rows for one customer"
      % (q5["total_rows"], q5["unique_customers"], q5["duplicate_rows"],
         q5["largest_group"]))

q6 = results["Q6"]
print("Q6  Cleanliness: %d rows (%.2f%%) were fully clean before, %d "
      "rows (%.2f%%) are fully clean after; %d rows (%.2f%%) are still "
      "unusable (no valid phone and no valid email)"
      % (q6["clean_before"], q6["pct_clean_before"],
         q6["clean_after"], q6["pct_clean_after"],
         q6["still_unusable"], q6["pct_unusable"]))
print("Q6b Dirty values per field (before -> after): name %d -> %d, "
      "phone %d -> %d, city %d -> %d, email %d -> %d"
      % (q6["name_dirty_before"], q6["name_dirty_after"],
         q6["phone_dirty_before"], q6["phone_dirty_after"],
         q6["city_dirty_before"], q6["city_dirty_after"],
         q6["email_dirty_before"], q6["email_dirty_after"]))
