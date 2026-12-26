# Project Documentation

## Purpose

ZIPTTO Night Owl Analytics evaluates whether midnight delivery is commercially viable for controlled expansion. The project combines data validation, SQL and Python analysis, experiment evaluation and a Streamlit dashboard.

## Data cleaning workflow

1. Read immutable CSV and JSON sources from `data/raw/`.
2. Canonicalize observed city variants.
3. Convert UTC `Z` timestamps to IST.
4. Preserve timezone-naive app timestamps as IST.
5. Remove exact full-row duplicate extra occurrences.
6. Quarantine test orders.
7. Partition delivered, refunded and cancelled records.
8. Link refunded suffix IDs to base delivered IDs.
9. Write analytics-ready files and a transformation audit to `data/processed/`.

Verified cleaning totals:

- Raw rows: 340,249
- Exact duplicate extra rows removed: 1,133
- Test orders: 911
- Cleaned non-test rows: 338,205
- Delivered orders: 319,394
- Refund transactions: 10,086
- Cancelled orders: 8,725

## SQL analysis

`sql/02_business_questions.sql` contains statements for all 12 original business questions. `sql/01_data_quality.sql` contains data-quality checks.

The questions cover:

1. Delivered order count
2. Net GMV by city
3. Night-order share
4. Night and day average order value
5. Night and day on-time percentage
6. Night and day contribution margin
7. City with the worst night margin
8. Night repeat rate
9. Night and day refund rate
10. Duplicate rows removed
11. Raw UTC timestamp count
12. Experiment orders per assigned user and lift

## KPI definitions

| KPI | Definition |
|---|---|
| Night | 00:00:00 through 03:59:59 IST |
| Since launch | 28 September 2026, 00:00 IST or later |
| Net GMV | Delivered GMV minus absolute refund GMV |
| Night repeat rate | Customers with at least two night orders divided by customers with at least one night order |
| On-time | Delivered minutes less than or equal to promised minutes |
| Net revenue | 22% × (GMV - discount) + delivery fee |
| Night contribution | Average night variable contribution minus allocated night store cost |

Canonical store-night cost:

- 16 night-enabled stores
- 57 eligible launch nights
- INR 2,300 per store-night
- INR 2,097,600 total fixed cost

## Experiment methodology

The unit of assignment is `customer_id`.

- Free delivery: 21,098 assigned customers
- Control: 20,902 assigned customers
- Free-delivery orders per assigned user: 0.752394
- Control orders per assigned user: 0.655009
- Relative lift: 14.867657%
- Orders-per-user bootstrap 95% lift CI: 9.941022% to 19.771488%

Night conversion is not statistically significant:

- Free: 21.528107%
- Control: 21.175007%
- P-value: 0.3772794577
- Absolute-difference 95% CI: [-0.004307, 0.011369]

The project treats repeated customer orders as clustered customer-level outcomes and does not claim unsupported causality.

## Dashboard

The Streamlit dashboard is organized into six sections:

1. Executive Overview
2. Unit Economics
3. City Performance
4. Customer Analytics
5. Experiment Analysis
6. Data Quality

It uses global city, week, reporting-period, hour-band and experiment filters. Filtered fixed-cost KPIs should be distinguished from the canonical 12-answer margins.

## Reproducibility

```powershell
& ".\.venv\Scripts\python.exe" scripts\run_cleaning.py
& ".\.venv\Scripts\python.exe" src\analysis.py
& ".\.venv\Scripts\python.exe" src\experiment.py
& ".\.venv\Scripts\python.exe" -m pytest -q
& ".\.venv\Scripts\python.exe" -m streamlit run dashboard/app.py
```

## Key limitations

- Store-night cost is allocated and is not a store-level audited profit statement.
- Conversion and AOV are not statistically distinguished from no effect.
- Weekly experiment effects are exploratory and not multiplicity-adjusted.
- External operational covariates are unavailable.
