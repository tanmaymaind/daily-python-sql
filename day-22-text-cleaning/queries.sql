-- Day 22 — Text Cleaning (advanced): messy customer records (SQL / SQLite).
-- Dataset: data/customers.csv — 2,000 customers of an Indian general
-- store (synthetic practice data, seed 22). Same 6 business questions
-- as python_analysis.py — answers must match the pandas run.
--
-- Cleaning rules (identical to the Python script), done once in the
-- `cleaned` view:
--   Names: trim + collapse spaces, drop a leading title (Mr./Mrs./Ms./
--     Dr./Shri), Title Case each word (first letter up, rest down).
--   Phones: usable when, after stripping spaces, dashes, '+' and
--     brackets, it is 10 digits, or 11 digits starting with 0, or 12
--     digits starting with 91. Letters, or any other length, is
--     invalid. Clean form is +91-XXXXXXXXXX.
--   Cities: nicknames and old names map to one canonical name
--     (Bombay/Mum/BOM -> Mumbai, Poona -> Pune, NGP -> Nagpur,
--     Aurangabad/Chh. Sambhajinagar -> Chhatrapati Sambhajinagar...);
--     anything else is Title Cased as-is.
--   Emails: lower-cased and trimmed; valid when there is text before
--     '@', a '.' after the '@', and no space inside.
--   Duplicates: after cleaning, two rows are the same customer when
--     clean name + clean phone (or clean email when the phone is
--     unusable) match. Rows with no usable contact at all are never
--     merged (their key carries their own customer_id).
--
-- SQLite has no regex and no Title Case, so the cleaning is built from
-- small pieces: TRIM + nested REPLACE collapses spaces, INSTR/SUBSTR
-- splits a value into words (names have at most 3 words), and
-- UPPER(SUBSTR(w,1,1)) || LOWER(SUBSTR(w,2)) capitalises one word.

CREATE VIEW cleaned AS
WITH s0 AS (
    SELECT customer_id,
        CASE WHEN TRIM(COALESCE(name, '')) = '' THEN NULL
             ELSE REPLACE(REPLACE(REPLACE(TRIM(name), '  ', ' '),
                                  '  ', ' '), '  ', ' ')
        END AS name_s,
        CASE WHEN TRIM(COALESCE(phone, '')) = '' THEN NULL
             ELSE TRIM(phone)
        END AS phone_s,
        CASE WHEN TRIM(COALESCE(email, '')) = '' THEN NULL
             ELSE REPLACE(REPLACE(REPLACE(TRIM(email), '  ', ' '),
                                  '  ', ' '), '  ', ' ')
        END AS email_s,
        CASE WHEN TRIM(COALESCE(city, '')) = '' THEN NULL
             ELSE REPLACE(REPLACE(REPLACE(TRIM(city), '  ', ' '),
                                  '  ', ' '), '  ', ' ')
        END AS city_s,
        signup_date
    FROM customers_raw
),
-- split the name into up to 3 words
nw AS (
    SELECT *,
        CASE WHEN name_s IS NULL THEN NULL
             WHEN INSTR(name_s, ' ') = 0 THEN name_s
             ELSE SUBSTR(name_s, 1, INSTR(name_s, ' ') - 1)
        END AS w1,
        CASE WHEN name_s IS NULL OR INSTR(name_s, ' ') = 0 THEN ''
             ELSE SUBSTR(name_s, INSTR(name_s, ' ') + 1)
        END AS rest1
    FROM s0
),
nw2 AS (
    SELECT *,
        CASE WHEN rest1 = '' THEN ''
             WHEN INSTR(rest1, ' ') = 0 THEN rest1
             ELSE SUBSTR(rest1, 1, INSTR(rest1, ' ') - 1)
        END AS w2,
        CASE WHEN rest1 = '' OR INSTR(rest1, ' ') = 0 THEN ''
             ELSE SUBSTR(rest1, INSTR(rest1, ' ') + 1)
        END AS rest2
    FROM nw
),
nw3 AS (
    SELECT *,
        CASE WHEN rest2 = '' THEN ''
             WHEN INSTR(rest2, ' ') = 0 THEN rest2
             ELSE SUBSTR(rest2, 1, INSTR(rest2, ' ') - 1)
        END AS w3
    FROM nw2
),
-- drop a leading title, remember that one was removed
nm AS (
    SELECT *,
        CASE WHEN LOWER(w1) IN ('mr.', 'mr', 'mrs.', 'mrs', 'ms.', 'ms',
                                'dr.', 'dr', 'shri') THEN w2 ELSE w1
        END AS n1,
        CASE WHEN LOWER(w1) IN ('mr.', 'mr', 'mrs.', 'mrs', 'ms.', 'ms',
                                'dr.', 'dr', 'shri') THEN w3 ELSE w2
        END AS n2,
        CASE WHEN LOWER(w1) IN ('mr.', 'mr', 'mrs.', 'mrs', 'ms.', 'ms',
                                'dr.', 'dr', 'shri') THEN '' ELSE w3
        END AS n3,
        CASE WHEN LOWER(w1) IN ('mr.', 'mr', 'mrs.', 'mrs', 'ms.', 'ms',
                                'dr.', 'dr', 'shri') THEN 1 ELSE 0
        END AS title_removed
    FROM nw3
),
-- Title Case each word
nc AS (
    SELECT *,
        UPPER(SUBSTR(n1, 1, 1)) || LOWER(SUBSTR(n1, 2)) AS c1,
        UPPER(SUBSTR(n2, 1, 1)) || LOWER(SUBSTR(n2, 2)) AS c2,
        UPPER(SUBSTR(n3, 1, 1)) || LOWER(SUBSTR(n3, 2)) AS c3
    FROM nm
),
nm2 AS (
    SELECT *,
        CASE WHEN name_s IS NULL THEN NULL
             WHEN TRIM(c1 || ' ' || c2 || ' ' || c3) = '' THEN NULL
             ELSE TRIM(c1 || ' ' || c2 || ' ' || c3)
        END AS clean_name
    FROM nc
),
nm3 AS (
    SELECT *,
        CASE WHEN name_s IS NOT NULL AND name_s <> clean_name
             THEN 1 ELSE 0
        END AS name_changed
    FROM nm2
),
-- strip the phone down to digits only
ph AS (
    SELECT *,
        REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(phone_s, ' ', ''),
            '-', ''), '+', ''), '(', ''), ')', '') AS digits
    FROM nm3
),
ph2 AS (
    SELECT *,
        CASE WHEN phone_s IS NULL THEN 'missing'
             WHEN phone_s GLOB '*[A-Za-z]*' THEN 'invalid'
             WHEN LENGTH(phone_s) = 10
                  AND phone_s NOT GLOB '*[^0-9]*' THEN 'valid as-is'
             WHEN LENGTH(digits) = 10 THEN 'fixable'
             WHEN LENGTH(digits) = 11 AND SUBSTR(digits, 1, 1) = '0'
                  THEN 'fixable'
             WHEN LENGTH(digits) = 12 AND SUBSTR(digits, 1, 2) = '91'
                  THEN 'fixable'
             ELSE 'invalid'
        END AS phone_cat
    FROM ph
),
ph3 AS (
    SELECT *,
        CASE WHEN phone_cat IN ('valid as-is', 'fixable') THEN '+91-' ||
             CASE WHEN LENGTH(digits) = 10 THEN digits
                  WHEN LENGTH(digits) = 11 THEN SUBSTR(digits, 2)
                  WHEN LENGTH(digits) = 12 THEN SUBSTR(digits, 3)
             END
             ELSE NULL
        END AS clean_phone
    FROM ph2
),
-- split the city into up to 2 words (for the Title Case fallback)
cw AS (
    SELECT *,
        CASE WHEN city_s IS NULL THEN NULL
             WHEN INSTR(city_s, ' ') = 0 THEN city_s
             ELSE SUBSTR(city_s, 1, INSTR(city_s, ' ') - 1)
        END AS cw1,
        CASE WHEN city_s IS NULL OR INSTR(city_s, ' ') = 0 THEN ''
             ELSE SUBSTR(city_s, INSTR(city_s, ' ') + 1)
        END AS cw2
    FROM ph3
),
ct AS (
    SELECT *,
        CASE WHEN city_s IS NULL THEN NULL
             WHEN LOWER(city_s) IN ('mumbai', 'bombay', 'mum', 'bom',
                                    'mumbay') THEN 'Mumbai'
             WHEN LOWER(city_s) IN ('pune', 'poona', 'puna', 'punee')
                  THEN 'Pune'
             WHEN LOWER(city_s) IN ('nagpur', 'ngp') THEN 'Nagpur'
             WHEN LOWER(city_s) IN ('nashik', 'nasik', 'nsk')
                  THEN 'Nashik'
             WHEN LOWER(city_s) IN ('aurangabad',
                                    'chhatrapati sambhajinagar',
                                    'chh. sambhajinagar',
                                    'chh sambhajinagar',
                                    'sambhajinagar')
                  THEN 'Chhatrapati Sambhajinagar'
             WHEN LOWER(city_s) IN ('thane', 'thana') THEN 'Thane'
             WHEN LOWER(city_s) IN ('kolhapur', 'klp') THEN 'Kolhapur'
             WHEN LOWER(city_s) = 'satara' THEN 'Satara'
             WHEN LOWER(city_s) IN ('solapur', 'sholapur') THEN 'Solapur'
             WHEN LOWER(city_s) IN ('jalgaon', 'jlg') THEN 'Jalgaon'
             WHEN LOWER(city_s) IN ('delhi', 'new delhi', 'dilli')
                  THEN 'Delhi'
             WHEN LOWER(city_s) = 'latur' THEN 'Latur'
             WHEN LOWER(city_s) = 'amravati' THEN 'Amravati'
             WHEN LOWER(city_s) = 'akola' THEN 'Akola'
             WHEN LOWER(city_s) = 'nanded' THEN 'Nanded'
             WHEN LOWER(city_s) = 'sangli' THEN 'Sangli'
             WHEN LOWER(city_s) = 'dhule' THEN 'Dhule'
             ELSE TRIM(UPPER(SUBSTR(cw1, 1, 1)) || LOWER(SUBSTR(cw1, 2))
                       || ' ' ||
                       UPPER(SUBSTR(cw2, 1, 1)) || LOWER(SUBSTR(cw2, 2)))
        END AS clean_city
    FROM cw
),
ct2 AS (
    SELECT *,
        CASE WHEN city_s IS NOT NULL AND city_s <> clean_city
             THEN 1 ELSE 0
        END AS city_changed
    FROM ct
),
-- email: lower-case, and valid when text before '@', a '.' after it,
-- and no space inside
em AS (
    SELECT *,
        CASE WHEN email_s IS NULL THEN NULL ELSE LOWER(email_s) END
            AS clean_email
    FROM ct2
),
em2 AS (
    SELECT *,
        CASE WHEN clean_email IS NULL THEN 0
             WHEN INSTR(clean_email, '@') > 1
                  AND INSTR(SUBSTR(clean_email,
                                   INSTR(clean_email, '@') + 1), '.') > 0
                  AND INSTR(clean_email, ' ') = 0 THEN 1
             ELSE 0
        END AS email_valid,
        CASE WHEN email_s IS NOT NULL AND email_s <> LOWER(email_s)
             THEN 1 ELSE 0
        END AS email_changed
    FROM em
),
fl AS (
    SELECT *,
        COALESCE(clean_name, '') || '|' ||
            COALESCE(clean_phone, clean_email,
                     'ROW-' || customer_id) AS dedupe_key,
        CASE WHEN name_s IS NULL OR name_changed = 1
                  OR phone_cat <> 'valid as-is'
                  OR city_s IS NULL OR city_changed = 1
                  OR email_s IS NULL OR email_valid = 0
                  OR email_changed = 1 THEN 1 ELSE 0
        END AS has_problem,
        CASE WHEN name_s IS NOT NULL AND name_changed = 0
                  AND phone_cat = 'valid as-is'
                  AND city_s IS NOT NULL AND city_changed = 0
                  AND (email_s IS NULL
                       OR (email_valid = 1 AND email_changed = 0))
             THEN 1 ELSE 0
        END AS fully_clean_before,
        CASE WHEN clean_name IS NOT NULL AND clean_phone IS NOT NULL
                  AND clean_city IS NOT NULL
                  AND (clean_email IS NULL OR email_valid = 1)
             THEN 1 ELSE 0
        END AS fully_clean_after,
        CASE WHEN clean_phone IS NULL
                  AND (clean_email IS NULL OR email_valid = 0)
             THEN 1 ELSE 0
        END AS still_unusable
    FROM em2
)
SELECT customer_id, name_s, clean_name, name_changed, title_removed,
       phone_s, phone_cat, clean_phone, city_s, clean_city, city_changed,
       email_s, clean_email, email_valid, email_changed, dedupe_key,
       has_problem, fully_clean_before, fully_clean_after, still_unusable
FROM fl;

-- Q1: overview — total rows, missing per field, rows with a problem
SELECT COUNT(*) AS total_rows,
    SUM(CASE WHEN name_s IS NULL THEN 1 ELSE 0 END) AS missing_name,
    SUM(CASE WHEN phone_s IS NULL THEN 1 ELSE 0 END) AS missing_phone,
    SUM(CASE WHEN email_s IS NULL THEN 1 ELSE 0 END) AS missing_email,
    SUM(CASE WHEN city_s IS NULL THEN 1 ELSE 0 END) AS missing_city,
    SUM(has_problem) AS rows_with_problem,
    ROUND(100.0 * SUM(has_problem) / COUNT(*), 2) AS pct_with_problem
FROM cleaned;

-- Q2: names — how many changed, titles removed, distinct before vs after
SELECT SUM(name_changed) AS names_changed,
    SUM(title_removed) AS titles_removed,
    COUNT(DISTINCT name_s) AS distinct_raw_names,
    COUNT(DISTINCT clean_name) AS distinct_clean_names
FROM cleaned;

-- Q3: phones — valid as-is, fixable, invalid, missing; valid after cleaning
SELECT
    SUM(CASE WHEN phone_cat = 'valid as-is' THEN 1 ELSE 0 END)
        AS valid_asis,
    SUM(CASE WHEN phone_cat = 'fixable' THEN 1 ELSE 0 END) AS fixable,
    SUM(CASE WHEN phone_cat = 'invalid' THEN 1 ELSE 0 END) AS invalid,
    SUM(CASE WHEN phone_cat = 'missing' THEN 1 ELSE 0 END) AS missing,
    SUM(CASE WHEN clean_phone IS NOT NULL THEN 1 ELSE 0 END)
        AS valid_after
FROM cleaned;

-- Q4: cities — rows changed, missing, distinct spellings before vs after
SELECT SUM(city_changed) AS cities_changed,
    SUM(CASE WHEN city_s IS NULL THEN 1 ELSE 0 END) AS missing_city,
    COUNT(DISTINCT city_s) AS distinct_raw_cities,
    COUNT(DISTINCT clean_city) AS distinct_clean_cities
FROM cleaned;

-- Q4b: top 5 cities after cleaning
SELECT clean_city AS city, COUNT(*) AS customers
FROM cleaned
WHERE clean_city IS NOT NULL
GROUP BY clean_city
ORDER BY customers DESC, city ASC
LIMIT 5;

-- Q5: duplicates — rows that vanish after dedupe, unique customers,
-- biggest group for one customer
SELECT COUNT(*) AS total_rows,
    COUNT(DISTINCT dedupe_key) AS unique_customers,
    COUNT(*) - COUNT(DISTINCT dedupe_key) AS duplicate_rows,
    (SELECT MAX(cnt) FROM
        (SELECT COUNT(*) AS cnt FROM cleaned GROUP BY dedupe_key))
        AS largest_group
FROM cleaned;

-- Q6: cleanliness — fully clean rows before vs after, still-unusable
-- rows, and dirty values per field before vs after cleaning
SELECT SUM(fully_clean_before) AS clean_before,
    ROUND(100.0 * SUM(fully_clean_before) / COUNT(*), 2)
        AS pct_clean_before,
    SUM(fully_clean_after) AS clean_after,
    ROUND(100.0 * SUM(fully_clean_after) / COUNT(*), 2)
        AS pct_clean_after,
    SUM(still_unusable) AS still_unusable,
    ROUND(100.0 * SUM(still_unusable) / COUNT(*), 2) AS pct_unusable,
    SUM(CASE WHEN name_s IS NULL OR name_changed = 1 THEN 1 ELSE 0 END)
        AS name_dirty_before,
    SUM(CASE WHEN clean_name IS NULL THEN 1 ELSE 0 END)
        AS name_dirty_after,
    SUM(CASE WHEN phone_cat <> 'valid as-is' THEN 1 ELSE 0 END)
        AS phone_dirty_before,
    SUM(CASE WHEN clean_phone IS NULL THEN 1 ELSE 0 END)
        AS phone_dirty_after,
    SUM(CASE WHEN city_s IS NULL OR city_changed = 1 THEN 1 ELSE 0 END)
        AS city_dirty_before,
    SUM(CASE WHEN clean_city IS NULL THEN 1 ELSE 0 END)
        AS city_dirty_after,
    SUM(CASE WHEN email_s IS NULL OR email_valid = 0
                  OR email_changed = 1 THEN 1 ELSE 0 END)
        AS email_dirty_before,
    SUM(CASE WHEN clean_email IS NULL OR email_valid = 0 THEN 1 ELSE 0 END)
        AS email_dirty_after
FROM cleaned;
