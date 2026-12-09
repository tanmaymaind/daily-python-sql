"""Day 22 — Text Cleaning (advanced): messy customer records (Python / pandas).

Business question: my shop's customer list has 2,000 rows, but the same
person shows up as 'RAHUL SHARMA', 'Mr. Rahul  Sharma' and 'rahul
sharma' -- with phones like '+91 98765 43210' and '09876543210' -- so
how dirty is the list, and how many real, contactable customers do I
actually have after cleaning it?

Dataset: data/customers.csv (2,000 rows, 6 columns), customers of an
Indian general store (synthetic practice data, seed 22). The mess was
put in on purpose: mixed-case names, titles (Mr./Mrs./Dr.), extra
spaces, phones in 6 different formats plus wrong-length and
letter-filled ones, city nicknames (Bombay, Poona, NGP...), emails in
upper case or broken, and 60 near-duplicate rows (same person, messy
formatting). Same 6 business questions as queries.sql -- answers must
match the SQL run.

Cleaning rules (identical in both scripts):
  Names: trim + collapse spaces, drop a leading title (Mr./Mrs./Ms./
    Dr./Shri), Title Case each word.
  Phones: a phone is usable when, after stripping spaces, dashes, '+'
    and brackets, it is 10 digits, or 11 digits starting with 0, or 12
    digits starting with 91. Anything with letters, or any other
    length, is invalid. Clean form is +91-XXXXXXXXXX.
  Cities: nicknames and old names map to one canonical name
    (Bombay/Mum/BOM -> Mumbai, Poona -> Pune, NGP -> Nagpur,
    Aurangabad/Chh. Sambhajinagar -> Chhatrapati Sambhajinagar...);
    anything else is Title Cased as-is.
  Emails: lower-cased and trimmed; valid when there is text before
    '@', a '.' after the '@', and no space inside.
  Duplicates: after cleaning, two rows are the same customer when
    clean name + clean phone (or clean email when the phone is unusable)
    match. Rows with no usable contact at all are never merged.
"""
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

TITLES = {"mr.", "mr", "mrs.", "mrs", "ms.", "ms", "dr.", "dr", "shri"}

CITY_MAP = {
    "mumbai": "Mumbai", "bombay": "Mumbai", "mum": "Mumbai",
    "bom": "Mumbai", "mumbay": "Mumbai",
    "pune": "Pune", "poona": "Pune", "puna": "Pune", "punee": "Pune",
    "nagpur": "Nagpur", "ngp": "Nagpur",
    "nashik": "Nashik", "nasik": "Nashik", "nsk": "Nashik",
    "aurangabad": "Chhatrapati Sambhajinagar",
    "chhatrapati sambhajinagar": "Chhatrapati Sambhajinagar",
    "chh. sambhajinagar": "Chhatrapati Sambhajinagar",
    "chh sambhajinagar": "Chhatrapati Sambhajinagar",
    "sambhajinagar": "Chhatrapati Sambhajinagar",
    "thane": "Thane", "thana": "Thane",
    "kolhapur": "Kolhapur", "klp": "Kolhapur",
    "satara": "Satara",
    "solapur": "Solapur", "sholapur": "Solapur",
    "jalgaon": "Jalgaon", "jlg": "Jalgaon",
    "delhi": "Delhi", "new delhi": "Delhi", "dilli": "Delhi",
    "latur": "Latur", "amravati": "Amravati", "akola": "Akola",
    "nanded": "Nanded", "sangli": "Sangli", "dhule": "Dhule",
}


def collapse(raw):
    """None for a blank value, else trimmed with single spaces."""
    if raw is None or raw.strip() == "":
        return None
    return " ".join(raw.split())


def cap(word):
    """Capitalise one word the SQL way: first letter up, rest down."""
    return word[:1].upper() + word[1:].lower()


def clean_name(raw):
    """Return (clean_name, changed, title_removed)."""
    s = collapse(raw)
    if s is None:
        return None, 0, 0
    words = s.split(" ")
    title_removed = 0
    if words[0].lower() in TITLES:
        words = words[1:]
        title_removed = 1
    clean = " ".join(cap(w) for w in words) if words else None
    if clean == "":
        clean = None
    return clean, (1 if raw is not None and s != clean else 0), title_removed


def clean_phone(raw):
    """Return (category, clean_phone). Category is one of
    'missing', 'valid as-is', 'fixable', 'invalid'."""
    if raw is None or raw.strip() == "":
        return "missing", None
    s = raw.strip()
    if any(c.isalpha() for c in s):
        return "invalid", None
    digits = re.sub(r"[^0-9]", "", s)
    if len(s) == 10 and s.isdigit():
        return "valid as-is", "+91-" + digits
    if len(digits) == 10:
        return "fixable", "+91-" + digits
    if len(digits) == 11 and digits[0] == "0":
        return "fixable", "+91-" + digits[1:]
    if len(digits) == 12 and digits[:2] == "91":
        return "fixable", "+91-" + digits[2:]
    return "invalid", None


def clean_city(raw):
    """Return (clean_city, changed)."""
    s = collapse(raw)
    if s is None:
        return None, 0
    clean = CITY_MAP.get(s.lower())
    if clean is None:
        clean = " ".join(cap(w) for w in s.split(" "))
    return clean, (1 if s != clean else 0)


def clean_email(raw):
    """Return (clean_email, valid, changed)."""
    s = None if raw is None or raw.strip() == "" else raw.strip()
    if s is None:
        return None, 0, 0
    clean = s.lower()
    at = clean.find("@")
    valid = (1 if at > 0 and "." in clean[at + 1:] and " " not in clean
             else 0)
    return clean, valid, (1 if s != clean else 0)


df = pd.read_csv("data/customers.csv", dtype=str, keep_default_na=False)
df["name_s"] = df["name"].map(collapse)
df["phone_s"] = df["phone"].map(
    lambda v: None if v.strip() == "" else v.strip())
df["email_s"] = df["email"].map(
    lambda v: None if v.strip() == "" else v.strip())
df["city_s"] = df["city"].map(collapse)

name_res = df["name"].map(clean_name)
df["clean_name"] = [r[0] for r in name_res]
df["name_changed"] = [r[1] for r in name_res]
df["title_removed"] = [r[2] for r in name_res]

phone_res = df["phone"].map(clean_phone)
df["phone_cat"] = [r[0] for r in phone_res]
df["clean_phone"] = [r[1] for r in phone_res]

city_res = df["city"].map(clean_city)
df["clean_city"] = [r[0] for r in city_res]
df["city_changed"] = [r[1] for r in city_res]

email_res = df["email"].map(clean_email)
df["clean_email"] = [r[0] for r in email_res]
df["email_valid"] = [r[1] for r in email_res]
df["email_changed"] = [r[2] for r in email_res]

df["dedupe_key"] = [
    (row.clean_name or "") + "|"
    + (row.clean_phone or row.clean_email or "ROW-" + row.customer_id)
    for row in df.itertuples()
]

df["has_problem"] = (
    df["name_s"].isna()
    | (df["name_changed"] == 1)
    | (df["phone_cat"] != "valid as-is")
    | df["city_s"].isna()
    | (df["city_changed"] == 1)
    | df["email_s"].isna()
    | (df["email_valid"] == 0)
    | (df["email_changed"] == 1)
).astype(int)

df["fully_clean_before"] = (
    df["name_s"].notna() & (df["name_changed"] == 0)
    & (df["phone_cat"] == "valid as-is")
    & df["city_s"].notna() & (df["city_changed"] == 0)
    & (df["email_s"].isna()
       | ((df["email_valid"] == 1) & (df["email_changed"] == 0)))
).astype(int)

df["fully_clean_after"] = (
    df["clean_name"].notna() & df["clean_phone"].notna()
    & df["clean_city"].notna()
    & (df["clean_email"].isna() | (df["email_valid"] == 1))
).astype(int)

df["still_unusable"] = (
    df["clean_phone"].isna()
    & (df["clean_email"].isna() | (df["email_valid"] == 0))
).astype(int)

# per-field dirt, before vs after cleaning (for the chart + Q6)
df["name_dirty_before"] = (df["name_s"].isna()
                           | (df["name_changed"] == 1)).astype(int)
df["name_dirty_after"] = df["clean_name"].isna().astype(int)
df["phone_dirty_before"] = (df["phone_cat"] != "valid as-is").astype(int)
df["phone_dirty_after"] = df["clean_phone"].isna().astype(int)
df["city_dirty_before"] = (df["city_s"].isna()
                           | (df["city_changed"] == 1)).astype(int)
df["city_dirty_after"] = df["clean_city"].isna().astype(int)
df["email_dirty_before"] = (df["email_s"].isna()
                            | (df["email_valid"] == 0)
                            | (df["email_changed"] == 1)).astype(int)
df["email_dirty_after"] = (df["clean_email"].isna()
                           | (df["email_valid"] == 0)).astype(int)

n = len(df)
print("Q1  Overview: %d rows; missing name %d, phone %d, email %d, city "
      "%d; %d rows (%.2f%%) have at least one problem"
      % (n, df["name_s"].isna().sum(), df["phone_s"].isna().sum(),
         df["email_s"].isna().sum(), df["city_s"].isna().sum(),
         df["has_problem"].sum(), 100.0 * df["has_problem"].sum() / n))

print("Q2  Names: %d names changed by cleaning, %d titles removed; "
      "%d distinct raw names vs %d distinct clean names"
      % (df["name_changed"].sum(), df["title_removed"].sum(),
         df["name_s"].nunique(), df["clean_name"].nunique()))

print("Q3  Phones: %d valid as-is, %d fixable, %d invalid, %d missing; "
      "%d valid after cleaning"
      % ((df["phone_cat"] == "valid as-is").sum(),
         (df["phone_cat"] == "fixable").sum(),
         (df["phone_cat"] == "invalid").sum(),
         (df["phone_cat"] == "missing").sum(),
         df["clean_phone"].notna().sum()))

print("Q4  Cities: %d rows changed by standardisation, %d missing; "
      "%d distinct raw spellings vs %d distinct clean cities"
      % (df["city_changed"].sum(), df["city_s"].isna().sum(),
         df["city_s"].nunique(), df["clean_city"].nunique()))
top5 = (df[df["clean_city"].notna()]["clean_city"]
        .value_counts()
        .rename_axis("city").reset_index(name="customers")
        .sort_values(["customers", "city"], ascending=[False, True])
        .head(5))
for row in top5.itertuples():
    print("Q4b %s: %d customers" % (row.city, row.customers))

key_counts = df["dedupe_key"].value_counts()
print("Q5  Duplicates: %d rows collapse into %d unique customers, so "
      "%d duplicate rows; largest group is %d rows for one customer"
      % (n, key_counts.size, n - key_counts.size, key_counts.max()))

print("Q6  Cleanliness: %d rows (%.2f%%) were fully clean before, %d "
      "rows (%.2f%%) are fully clean after; %d rows (%.2f%%) are still "
      "unusable (no valid phone and no valid email)"
      % (df["fully_clean_before"].sum(),
         100.0 * df["fully_clean_before"].sum() / n,
         df["fully_clean_after"].sum(),
         100.0 * df["fully_clean_after"].sum() / n,
         df["still_unusable"].sum(),
         100.0 * df["still_unusable"].sum() / n))
print("Q6b Dirty values per field (before -> after): name %d -> %d, "
      "phone %d -> %d, city %d -> %d, email %d -> %d"
      % (df["name_dirty_before"].sum(), df["name_dirty_after"].sum(),
         df["phone_dirty_before"].sum(), df["phone_dirty_after"].sum(),
         df["city_dirty_before"].sum(), df["city_dirty_after"].sum(),
         df["email_dirty_before"].sum(), df["email_dirty_after"].sum()))

# Chart: dirty values per field, before vs after cleaning.
fields = ["Name", "Phone", "City", "Email"]
before = [int(df["name_dirty_before"].sum()),
          int(df["phone_dirty_before"].sum()),
          int(df["city_dirty_before"].sum()),
          int(df["email_dirty_before"].sum())]
after = [int(df["name_dirty_after"].sum()),
         int(df["phone_dirty_after"].sum()),
         int(df["city_dirty_after"].sum()),
         int(df["email_dirty_after"].sum())]
fig, ax = plt.subplots(figsize=(8, 4.5))
x = range(len(fields))
w = 0.36
b1 = ax.bar([i - w / 2 for i in x], before, w, label="Before cleaning",
            color="#c0392b")
b2 = ax.bar([i + w / 2 for i in x], after, w, label="After cleaning",
            color="#27ae60")
for bars in (b1, b2):
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 18,
                str(int(bar.get_height())), ha="center", va="bottom",
                fontsize=10)
ax.set_xticks(list(x))
ax.set_xticklabels(fields)
ax.set_ylabel("Rows with a problem")
ax.set_title("Dirty values per field: before vs after cleaning (2,000 rows)")
ax.set_ylim(0, max(before) * 1.18)
ax.legend()
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("chart.svg", format="svg")
print("Chart saved to chart.svg")
