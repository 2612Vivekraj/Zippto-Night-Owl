# Analytical Methodology

## Scope

This methodology documents how the existing project answers the 12 business questions in [../questions.md](../questions.md). It does not introduce new business definitions.

## Data cleaning

### Duplicate handling

The cleaning pipeline removes only extra rows that are exact copies across every source column. Repeated order IDs are not all removed. The audit distinguishes exact duplicates from conflicting repeated-ID records.

Verified result: 1,133 exact duplicate extra rows were removed.

### Status partition

Raw records are retained by status:

- `DELIVERED` → delivered-order fact
- `REFUNDED` → refund transaction fact
- `CANCELLED` → cancelled-order fact
- `is_test=True` → test-order quarantine

### Timestamp normalization

- `legacy_pos` timestamps ending in `Z` are parsed as UTC and converted to IST.
- `app` timestamps are timezone-naive and are preserved as IST under the project source convention.
- Invalid or missing timestamps are excluded from time-dependent calculations.

### City normalization

Only observed city variants are mapped to the four canonical cities: Bengaluru, Mumbai, Gurugram and Hyderabad.

## Night and launch definitions

- Night: hour 0, 1, 2 or 3.
- Day: every hour outside 0–3.
- Launch: 28 September 2026 at 00:00 IST.
- Reporting horizon: through 23 November 2026.

## Contribution margin

### Net revenue

```text
Net revenue = 22% × (GMV - discount) + delivery_fee
```

### Variable contribution

```text
Variable contribution =
    net revenue
    - packaging cost
    - rider cost for order hour
```

### Night contribution margin

```text
Night contribution margin =
    average night variable contribution
    - (allocated night store cost / night delivered orders)
```

For the canonical 12-answer view:

- Night-enabled stores: 16
- Eligible nights: 57
- Store cost per store-night: INR 2,300
- Total allocated cost: INR 2,097,600
- Night delivered orders: 29,565
- Night store cost per night order: INR 70.948757
- Night variable contribution: INR 48.718237
- Night contribution margin: -INR 22.230519

Day contribution margin is the average day variable contribution, with no allocated night store cost:

`INR 97.186891`

## Refund rate

```text
Refund rate =
    absolute refund GMV / delivered GMV × 100
```

Refund transactions are separate negative-GMV records and are not included in delivered-order counts or average order value denominators.

Verified rates:

- Night: 3.717257%
- Day: 1.661386%

## Repeat rate

```text
Night repeat rate =
    customers with at least 2 night orders /
    customers with at least 1 night order × 100
```

Verified result: 85.805085%.

## On-time percentage

```text
On-time percentage =
    delivered orders where delivered_minutes <= promised_minutes /
    delivered orders with both values present × 100
```

Verified results:

- Night: 80.297649%
- Day: 66.569056%

## Independent reconciliation

[src/analysis.py](../src/analysis.py) recalculates each answer in Python. [sql/02_business_questions.sql](../sql/02_business_questions.sql) calculates the equivalent results in SQLite.

The reconciliation treats differences above the established tolerance as a pipeline failure.

## Limitations

- Allocated store cost is a portfolio calculation, not a store-level profitability statement.
- Dashboard filters may use a filtered fixed-cost allocation and should be distinguished from canonical all-period answers.
- Refund, on-time and customer metrics follow the explicit project definitions.
- Customer, store and rider data do not include every external operational factor.
