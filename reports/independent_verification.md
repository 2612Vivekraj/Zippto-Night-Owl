# Independent Verification Report

**Scope:** Independently recomputed from raw and processed files; the repair log and prior reports were not used as supporting evidence.  
**Audit date:** 2026-12-24

## Summary

| Item | Status | Result |
|---|---|---|
| All 12 answers | PASS | Independent Python and SQLite results reconcile |
| Contribution margin formula | PASS | Formula, rider cost, packaging, and fixed allocation reconcile |
| Refund incorporation | PASS | 10,086 linked refund transactions are negative and excluded from delivered counts |
| INR 2,097,600 store cost | PASS | 16 Ã— 57 Ã— INR 2,300 |
| 319,394 delivered orders | PASS | Independently reconciles raw statuses, exact deduplication, and test removal |
| 1,133 duplicate rows | PASS | Direct raw CSV exact-row count gives 1,133 extra rows |
| 10,086 refund links | PASS | Every refund suffix has a matching delivered base ID |
| 14.87% experiment lift | PASS | Orders-per-assigned-user lift is statistically significant |
| 95% confidence intervals | PASS | Reported conversion and lift intervals reconcile |
| Dashboard reconciliation | NEEDS REVIEW | Core night/day values reconcile; overall dashboard contribution KPI is filter-sensitive and should be explicitly labeled |

## 1. All 12 business answers

**Status: PASS**

Supporting independent calculations:

- Raw rows: **340,249**
- Cleaned delivered orders: **319,394**
- Net GMV since launch:
  - Bengaluru: **INR 32,366,589.84**
  - Mumbai: **INR 29,372,372.42**
  - Gurugram: **INR 17,152,475.89**
  - Hyderabad: **INR 16,942,759.58**
- Night share since launch: **16.890329%**
- Night AOV: **INR 475.099927**
- Day AOV: **INR 575.356739**
- Night on-time: **80.297649%**
- Day on-time: **66.569056%**
- Night contribution margin: **-INR 22.230519 per night delivered order**
- Day contribution margin: **INR 97.186891 per delivered day order**
- Worst night-margin city: **Hyderabad**
- Worst city night margin: **-INR 53.180767**
- Night repeat rate: **85.805085%**
- Night refund rate: **3.717257%**
- Day refund rate: **1.661386%**
- Exact duplicate rows removed: **1,133**
- Raw UTC rows: **102,224**
- Free-delivery orders per assigned user: **0.752394**
- Control orders per assigned user: **0.655009**
- Lift: **14.867657%**

Evidence:
- [questions.md](../questions.md)
- [sql/02_business_questions.sql](../sql/02_business_questions.sql)
- [src/analysis.py](../src/analysis.py)
- [12_business_answers.csv](../reports/12_business_answers.csv)

## 2. Contribution margin formula

**Status: PASS**

The source cost sheet states:

- Gross margin: **22%**
- Packaging: **INR 7 per order**
- Night store cost: **INR 2,300 per night-enabled store per night**
- Net revenue: **22% Ã— (GMV - discount) + delivery fee**

Independent night calculation:

- Night delivered orders since launch: **29,565**
- Night variable margin mean: **INR 48.718237**
- Allocated store cost per night order: **INR 2,097,600 / 29,565 = INR 70.948757**
- Night contribution margin: **48.718237 - 70.948757 = -INR 22.230519**

Independent day calculation:

- Day delivered orders: **145,476**
- Day variable margin mean: **INR 97.186891**
- No night store cost is allocated to day orders

City night margins independently calculated:

| City | Night CM |
|---|---:|
| Hyderabad | -INR 53.180767 |
| Gurugram | -INR 51.440941 |
| Mumbai | -INR 10.052026 |
| Bengaluru | -INR 2.302139 |

Evidence:
- [cost_sheet.json](../data/raw/cost_sheet.json)
- [cost_rider_by_hour.csv](../data/raw/cost_rider_by_hour.csv)
- [sql/02_business_questions.sql](../sql/02_business_questions.sql)
- [src/analysis.py](../src/analysis.py)

## 3. Refund incorporation

**Status: PASS**

- Raw refund rows: **10,128**
- Processed refund transactions: **10,086**
- The difference reflects exact duplicate/test-row cleaning before status partitioning.
- All processed refund rows are negative GMV.
- All processed refund IDs end in `-R`.
- All 10,086 processed refund records link to a base order ID that exists in delivered orders.
- Net GMV independently reconciles when delivered GMV is combined with negative refund GMV.

Evidence:
- [refund_transactions.csv](../data/processed/refund_transactions.csv)
- [cleaning.py](../src/cleaning.py)
- [sql/02_business_questions.sql](../sql/02_business_questions.sql)

## 4. INR 2,097,600 store cost

**Status: PASS**

Calculation:

- Launch date: **28 September 2026**
- Reporting horizon end: **23 November 2026**
- Eligible calendar nights: `23 Nov - 28 Sep + 1 = 57`
- Night-enabled stores: **16**
- Cost per store-night: **INR 2,300**
- Total: `16 Ã— 57 Ã— 2,300 = INR 2,097,600`

This cost includes store-nights even if an individual store-night has no delivered order. The fixed cost is therefore not omitted due to sparse order volume.

Evidence:
- [stores.csv](../data/raw/stores.csv)
- [cost_sheet.json](../data/raw/cost_sheet.json)
- [src/economics.py](../src/economics.py)
- [sql/02_business_questions.sql](../sql/02_business_questions.sql)

## 5. 319,394 delivered orders

**Status: PASS**

Independent reconciliation:

- Raw rows: **340,249**
- Exact duplicate extra rows: **1,133**
- Test rows remaining after exact deduplication: **911**
- Cleaned non-test rows: `340,249 - 1,133 - 911 = 338,205`
- Processed statuses:
  - Delivered: **319,394**
  - Refund: **10,086**
  - Cancelled: **8,725**
- Status sum: `319,394 + 10,086 + 8,725 = 338,205`

Evidence:
- [orders.csv](../data/raw/orders.csv)
- [delivered_orders.csv](../data/processed/delivered_orders.csv)
- [cleaning.py](../src/cleaning.py)

## 6. 1,133 duplicate rows

**Status: PASS**

A direct `csv.DictReader` signature check found:

- **1,133** duplicate extra rows
- **1,133** repeated exact-row signatures
- The processed transformation audit contains **1,133** `removed_exact_duplicate` actions

Repeated `order_id` values are not all removed. The cleaning code removes extra rows only when every source column matches an earlier row.

Evidence:
- [cleaning.py](../src/cleaning.py)
- [transformation_audit.csv](../data/processed/transformation_audit.csv)

## 7. 10,086 refund transactions

**Status: PASS**

Independent refund checks:

- Processed refund rows: **10,086**
- Refund rows with `linked_suffix`: **10,086**
- Refund rows whose base ID is absent from delivered orders: **0**
- Refund rows with negative GMV: **10,086**

Evidence:
- [refund_transactions.csv](../data/processed/refund_transactions.csv)
- [cleaning.py](../src/cleaning.py)
- [validation.py](../src/validation.py)

## 8. Experiment lift and statistical significance

**Status: PASS**

Customer-level results:

- Free delivery assigned users: **21,098**
- Control assigned users: **20,902**
- Free night orders: **15,874**
- Control night orders: **13,691**
- Free orders per assigned user: **15,874 / 21,098 = 0.752394**
- Control orders per assigned user: **13,691 / 20,902 = 0.655009**
- Lift: `(0.752394 / 0.655009 - 1) Ã— 100 = 14.867657%`
- Welch t-test p-value: **1.68473 Ã— 10^-10**

The 14.87% lift is statistically significant for **night orders per assigned user**. The customer-level bootstrap 95% lift CI is **[9.941022%, 19.771488%]** and excludes zero.

The result does not apply to conversion lift. Independent conversion results:

- Free conversion: **21.528107%**
- Control conversion: **21.175007%**
- Relative conversion lift: **1.667531%**
- Absolute difference: **0.3531 percentage points**
- P-value: **0.377279**
- 95% CI for absolute difference: **[-0.430719%, 1.136919%]**

The conversion lift is not statistically significant.

Evidence:
- [experiment_assignment.csv](../data/processed/experiment_assignment.csv)
- [experiment.py](../src/experiment.py)
- [experiment_results.csv](../reports/experiment_results.csv)

## 9. 95% confidence intervals

**Status: PASS**

Independently reproduced conversion and 14.87% lift intervals:

- Conversion difference CI: **[-0.00430719, 0.01136919]** in proportion units
- Orders-per-user lift bootstrap CI: **[9.941022%, 19.771488%]**
- Customer-level orders absolute difference CI: **[0.066378, 0.126868] orders**
- Night AOV difference CI includes zero: **[-INR 6.386820, INR 5.753404]**

Evidence:
- [experiment.py](../src/experiment.py)
- [experiment_results.csv](../reports/experiment_results.csv)

## 10. Dashboard versus SQL/Python

**Status: NEEDS REVIEW**

Confirmed:

- The dashboard uses cleaned delivered and refund processed files.
- It uses hour `>= 0 and < 4` for night classification.
- It uses 57 eligible nights and 16 night-enabled stores.
- City margin chart uses 22% net revenue, delivery fee, rider cost, packaging cost, and city-specific store cost allocation.
- Dashboard total delivered order, night AOV, day AOV, night repeat, on-time, and refund calculations can be derived from the same processed data.

Needs review:

- The dashboard date filter does not change the fixed 57-night store-cost horizon.
- The dashboard week filter does not reduce store-night fixed cost to selected week dates.
- The generic **Contribution margin / order** KPI for an "All" hour-band/all-filter view combines night and day variable margins then subtracts night store cost across all delivered orders. It is a filtered aggregate not listed as one of the 12-answer outputs.
- The dashboard night-only KPI uses the fixed store cost divided by all filtered night orders, but city/week-specific horizon behavior should be documented.

This is a presentation/definition issue, not evidence of a changed business result. The dashboard should label the generic KPI as `All-period delivered-order contribution margin` or provide separate validated Night and Day KPIs.

Evidence:
- [dashboard/app.py](../dashboard/app.py)
- [dashboard/data_loader.py](../dashboard/data_loader.py)
- [dashboard/components.py](../dashboard/components.py)
- [12_business_answers.csv](../reports/12_business_answers.csv)
