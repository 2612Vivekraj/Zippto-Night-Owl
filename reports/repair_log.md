# Repair Log

## Summary

The five pre-submission blockers identified in `reports/pre_submission_audit.md` were repaired in the existing project. No source dataset was deleted. The seven original CSV/JSON files were verified and moved from the project root into `data/raw/`.

## Files changed

- `src/config.py`
- `src/economics.py`
- `src/cleaning.py`
- `src/profiling.py`
- `src/analysis.py`
- `src/experiment.py`
- `sql/02_business_questions.sql`
- `dashboard/data_loader.py`
- `dashboard/app.py`
- `dashboard/components.py`
- `tests/test_dashboard.py`
- `tests/test_repairs.py`
- `reports/12_business_answers.md`
- `reports/12_business_answers.csv`
- `reports/experiment_analysis.md`
- `reports/experiment_results.csv`
- `reports/cfo_memo.md`
- `reports/data_quality_report.md`
- `reports/data_quality_summary.csv`
- `reports/cleaning_validation_report.md`
- `reports/cleaning_validation_summary.csv`
- `data/processed/*`

## Problems fixed

### Night boundary

- Replaced inclusive-hour-4 logic with `hour >= 0 and hour < 4`.
- Applied the corrected rule to SQL, Python, and dashboard classification.
- Added boundary tests for 00:00, 03:59, 04:00, and 04:01.

### Store-night cost

- Established a shared launch date of 28 September 2026.
- Derived the reporting horizon from the latest valid timestamp in cleaned/processed data.
- Verified 57 eligible calendar nights from launch through 23 November 2026.
- Counted only 16 night-enabled stores.
- Included all store-nights in the fixed cost allocation:
  - 16 stores × 57 nights × INR 2,300 = **INR 2,097,600**.
- Removed the 56-night contradiction from the experiment calculation.

### Contribution margin

- Added shared Python economics helpers for net revenue and variable contribution.
- Net revenue is 22% × (GMV - discount) + delivery fee.
- Rider cost is joined by order hour.
- Packaging and allocated night store cost are subtracted once.
- SQL and Python reconcile at:
  - Night: **-INR 22.230519 per delivered night order**
  - Day: **INR 97.186891 per delivered day order**

### Dataset paths

- Seven originals are under `data/raw/`:
  - `orders.csv`
  - `customers.csv`
  - `stores.csv`
  - `riders.csv`
  - `experiment_assignment.csv`
  - `cost_sheet.json`
  - `cost_rider_by_hour.csv`
- `README.md`, `requirements.txt`, and `questions.md` remain accessible at the project root.
- Cleaning now stages and reads raw sources from `data/raw/`.
- Profiling now reads raw sources from `data/raw/`.

### Reproducibility and audit

- Exact duplicate extra rows remain separately audited.
- Refund and cancellation partitions now receive row-level audit actions.
- UTC `Z` values are converted to `+05:30`; app timestamps remain explicitly marked as IST.
- Processed files were rebuilt from raw data.

## Test results

- **12 tests passed**
- Night boundary tests passed.
- UTC-to-IST tests passed.
- Duplicate handling tests passed.
- Zero-order store-night tests passed.
- SQL/Python reconciliation tests passed.
- Dashboard KPI reconciliation tests passed.

## SQL execution

- `sql/01_data_quality.sql`: 5 statements executed successfully.
- `sql/02_business_questions.sql`: 12 statements executed successfully.

## Pipeline execution

- Cleaning pipeline rebuilt processed data successfully.
- 319,394 delivered orders were retained.
- 10,086 refund transactions were retained and linked.
- 1,133 exact duplicate extra rows were removed.
- 12-answer analysis was recalculated successfully.
- Experiment analysis was recalculated with 57 eligible nights.
- Profiling reports were refreshed.
- Streamlit returned HTTP 200 in a headless smoke test.

## Recalculated output highlights

- Night share: **16.890329%**
- Night AOV: **INR 475.099927**
- Day AOV: **INR 575.356739**
- Night refund rate: **3.717257%**
- Day refund rate: **1.661386%**
- Night repeat rate: **85.805085%**
- Night contribution margin: **-INR 22.230519**
- Day contribution margin: **INR 97.186891**
- Free-delivery orders per assigned user: **0.752394**
- Control orders per assigned user: **0.655009**
- Free-delivery lift: **14.867657%**

## Remaining blockers

No blocker in the five repair areas remains. Deployment and GitHub push were not performed.
