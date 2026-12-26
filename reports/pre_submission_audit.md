# Pre-Submission Production Readiness Audit

**Audit scope:** Complete project structure, original and processed data, SQL, Python, dashboard, reports, tests, and path behavior.  
**Audit result:** **FAIL**

The project is internally useful and many calculations reconcile, but production readiness requires correction of a competition-rule boundary, store-night horizon inconsistencies, and a dashboard KPI formula before deployment.

## Finding summary

| Severity | Count |
|---|---:|
| CRITICAL | 3 |
| HIGH | 5 |
| MEDIUM | 4 |
| LOW | 2 |

## CRITICAL findings

### CRITICAL-1 - Night rule includes 04:00

- **Files:** `sql/02_business_questions.sql`; `src/analysis.py`; `src/experiment.py`; `dashboard/data_loader.py`; `dashboard/app.py`; `tests/test_dashboard.py`
- **Exact issue:** The implementation repeatedly classifies hours `0 <= hour <= 4`, and the SQL uses `BETWEEN 0 AND 4`. The competition rule is `00:00 <= timestamp < 05:00`, equivalently hour `0, 1, 2, 3`, not hour `4`.
- **Why it matters:** It can misclassify 04:00–04:59 records as night across share, AOV, on-time, contribution margin, repeat, refund, experiment, and dashboard filters. The current cleaned data contains **560 refund rows at hour 04**; they would currently affect night/refund classification, while delivered data contains no hour-04 rows in the present extract.
- **Recommended correction:** Replace every hour boundary with `hour >= 0 and hour < 4` or its explicit SQL equivalent. Update hour-band labels and tests accordingly. Re-run every dependent answer.

### CRITICAL-2 - Store-night horizon is inconsistent

- **Files:** `src/experiment.py`; `sql/02_business_questions.sql`; `src/analysis.py`; `dashboard/app.py`; `dashboard/components.py`; `reports/12_business_answers.md`; `reports/experiment_analysis.md`
- **Exact issue:** The experiment analysis derives **56 launch-night dates** from the delivered-order maximum; the 12-question analysis and SQL use **57 launch nights**; the SQL also hardcodes the 57-day horizon.
- **Why it matters:** The cleaned dataset has a record as late as **23 November 2026 05:03 IST**. Launch on **28 September 2026** makes the inclusive launch-to-end horizon 57 calendar nights, not 56 if the cleaned data horizon is the intended dataset end. Store-night cost is material and a one-day mismatch changes every allocated contribution margin.
- **Recommended correction:** Define one canonical dataset horizon in configuration, derived from the project source or explicit documented end date. Include each store-night on every night-enabled store, including nights with zero delivered orders. Remove 56/57 hardcoding except in a documented manifest.

### CRITICAL-3 - Dashboard contribution-margin KPI does not reconcile to the validated result

- **Files:** `dashboard/app.py`; `dashboard/components.py`
- **Exact issue:** The dashboard calculates overall `variable_margin.mean()` and then subtracts `night_store_cost_per_order` for night-delivered rows across the current selection. It does not separately calculate night and day contribution margins or use the same night-order fixed-cost denominator as the 12-answer analysis.
- **Why it matters:** The dashboard KPI could show a value that is neither the validated night margin, day margin, nor the validated aggregate result.
- **Recommended correction:** Reuse an explicitly defined metric function. For the unfiltered validated period, night margin must use night-only variable margin less `2300 * 16 night-enabled stores * launch_nights / night-order count`; day margin must be day-only variable margin with no night store cost. Show night and day separately and clearly label any filtered KPI.

## HIGH findings

### HIGH-1 - Original data files remain at the project root

- **Files:** root `orders.csv`, `customers.csv`, `stores.csv`, `riders.csv`, `experiment_assignment.csv`, `cost_sheet.json`, `cost_rider_by_hour.csv`
- **Exact issue:** Seven original source files are still at the project root while copies also exist under `data/raw/`.
- **Why it matters:** Root and raw copies can diverge, and reproducibility depends on one source of truth.
- **Recommended correction:** Do not delete anything. Move or copy the seven originals into `data/raw/` after confirming byte hashes, preserve a manifest of the move, and leave `README.md` and `requirements.txt` at the root. Keep `questions.md` at the root and optionally under `data/raw/` for source continuity.

### HIGH-2 - Cleaning and profiling paths depend on root source files

- **Files:** `src/cleaning.py`; `scripts/run_cleaning.py`; `src/profiling.py`
- **Exact issue:** `stage_raw_sources()` reads source names from `PROJECT_ROOT`, not from `data/raw/`. `src/profiling.py` also points directly to root CSV/JSON files. `run_cleaning.py` does read raw staged files once staging succeeds.
- **Why it matters:** After moving the originals to `data/raw/`, cleaning will raise `FileNotFoundError` and profiling will inspect the wrong location or fail.
- **Recommended correction:** Update `stage_raw_sources()` to accept an existing `data/raw/` source directory and not require root originals; update all profiling paths to `data/raw/`; retain explicit checks that raw files match the manifest.

### HIGH-3 - SQL uses hardcoded launch nights and store counts

- **Files:** `sql/02_business_questions.sql`
- **Exact issue:** Q6 hardcodes 16 stores and 57 nights. Q7 hardcodes 4 stores and 57 nights. It does not load `stores.night_enabled` or derive the dataset end date.
- **Why it matters:** Store count and horizon changes will silently change production answers.
- **Recommended correction:** Build CTEs that derive enabled-store counts from `stores` and launch nights from a canonical launch/end-date manifest or a store-night calendar. Separate fixed store-night cost from variable order margin.

### HIGH-4 - Dashboard store-night cost omits canonical zero-order nights

- **Files:** `dashboard/app.py`; `dashboard/components.py`
- **Exact issue:** Filtered `selected_launch_nights` is derived from distinct dates in filtered delivered night orders. Zero-order night dates are absent from that fact table.
- **Why it matters:** City/store filters or sparse periods can make fixed-cost allocation smaller or incorrectly change the KPI.
- **Recommended correction:** Build store-night dates from a canonical calendar joined to enabled stores and include dates with no delivered orders in the denominator or fixed-cost total.

### HIGH-5 - Weekly experiment horizon is inconsistent with cleaned dataset end

- **Files:** `src/experiment.py`; `reports/experiment_analysis.md`; `reports/experiment_results.csv`
- **Exact issue:** Experiment store-cost allocation uses the delivered-order maximum, **56 dates**, rather than the cleaned dataset horizon of **57 dates**.
- **Why it matters:** Contribution margin per assigned user is incorrect relative to the 57-night store-cost horizon.
- **Recommended correction:** Use a shared launch/end manifest and recompute store-cost allocation. Note this does not change conversion or orders-per-user, but it does change allocated contribution margin.

## MEDIUM findings

### MEDIUM-1 - Audit does not explicitly log every refund and status partition

- **Files:** `src/cleaning.py`; `src/validation.py`; `data/processed/transformation_audit.csv`
- **Exact issue:** The audit logs exact duplicates, city changes, timestamp changes, and test removals, but it does not add an audit row for every status/refund partition or refund-link transformation.
- **Why it matters:** The refund link and status split are transformations and should be independently auditable at row level.
- **Recommended correction:** Add audit actions such as `partition_delivered`, `partition_refund`, `partition_cancelled`, `refund_linked_suffix`, and `refund_unlinked` for each affected source row.

### MEDIUM-2 - Dashboard test suite tests chart creation but not metric correctness

- **Files:** `tests/test_dashboard.py`
- **Exact issue:** The suite verifies that chart objects exist and that filter dimensions are selected, but it does not compare KPI/chart values to the 12-answer or experiment reports.
- **Why it matters:** Chart factory and filter tests can pass while the dashboard contribution margin or refund rate is wrong.
- **Recommended correction:** Add assertions for known reconciled totals, night boundary, net GMV, 319,394 delivered orders, 1,133 duplicate removals, experiment counts, and exact chart traces.

### MEDIUM-3 - Night-band test data encodes the same inclusive-04 bug

- **Files:** `tests/test_dashboard.py`
- **Exact issue:** `test_all_four_filters` accepts `hour.between(0, 4)`, and `test_each_hour_band` expects the inclusive-04 result.
- **Why it matters:** Tests confirm the incorrect implementation rather than the competition brief.
- **Recommended correction:** Change expected night membership to hours `< 4` and add an explicit 04:00 boundary test.

### MEDIUM-4 - Dashboard period-summary table contains a null on-time lambda

- **Files:** `dashboard/app.py`
- **Exact issue:** The `period_summary` aggregation includes an `on_time` lambda returning `NaN`.
- **Why it matters:** The table presents a meaningless placeholder instead of a useful period-level metric.
- **Recommended correction:** Calculate on-time rate from delivered and promised minutes or remove the column.

## LOW findings

### LOW-1 - SQL 02 is a collection, not an executable end-to-end script

- **Files:** `sql/02_business_questions.sql`; `sql/01_data_quality.sql`
- **Exact issue:** The files reference table names but do not create or load schemas. Q01 through Q12 require pre-existing in-memory tables.
- **Why it matters:** It is executable only after an external loader and may not be portable between SQLite engines.
- **Recommended correction:** Add a clear database setup section or materialized staging view names and document the required table contracts.

### LOW-2 - Profiling and audit scripts do not have a unified entry point

- **Files:** `src/profiling.py`; `scripts/run_cleaning.py`; `src/analysis.py`; `src/experiment.py`
- **Exact issue:** Profiling, cleaning, business analysis, experiment analysis, and dashboard data loading are separate entry points without a single manifest-driven pipeline command.
- **Why it matters:** Operators can run stale reports or outputs in inconsistent order.
- **Recommended correction:** Add a manifest-ordered orchestration script or runbook that enforces pipeline sequence and source hashes.

## SQL-specific audit

- Q1 is correct: it counts cleaned delivered records.
- Q2 is correct in substance: delivered GMV plus negative linked refund GMV since launch. The current cleaning table confirms all 10,086 refunds are linked.
- Q3 is incorrect until hour 4 is excluded.
- Q4 is incorrect until hour 4 is excluded.
- Q5 is incorrect until hour 4 is excluded; null durations are already excluded.
- Q6 is directionally correct for variable cost and store-cost allocation, but hardcodes configuration and 57 nights and uses the wrong 04 boundary.
- Q7 is directionally correct for city grouping and fixed store allocation, but uses the wrong 04 boundary and hardcoded counts.
- Q8 is directionally correct and customer-granular; it uses the wrong 04 boundary.
- Q9 is directionally correct on the delivered-GMV denominator and negative refund treatment; it uses the wrong 04 boundary and should also enforce the refund-link status.
- Q10 is correct for exact duplicate extra rows.
- Q11 is correct for raw `T...Z` strings.
- Q12 is customer-level and does not treat orders independently; it uses the wrong 04 boundary.

## Python-specific audit

- `cleaning.py` correctly removes only exact full-row duplicates and does not remove every repeated order ID.
- `cleaning.py` separates delivered, refund, and cancelled populations and prefixes refund IDs by `-R` linkage.
- `analysis.py` reconciles the 12 answers to SQL, but uses the wrong hour-4 boundary.
- `experiment.py` aggregates by customer and does not treat orders as randomized users, but uses the wrong hour-4 boundary and 56-night store horizon.
- `validation.py` reports relationship, amount, duration, and refund-link checks, but uses cleaned non-test rows for relationship validation.
- `run_cleaning.py` is reproducible with hashes, but cannot stage originals after a root-to-raw move without path correction.

## Dashboard-specific audit

- Data loading and filters are sourced from processed data.
- City, week, experiment, refund, repeat, and hourly charts come from validated fact tables or validated reports.
- The night/day classification and night filter include hour 4 incorrectly.
- The executive contribution-margin KPI does not reconcile to the validated Q6 result.
- Data-quality relationship indicators show zero orphans, matching the cleaning report.
- Tests pass currently, but they do not contain sufficient business-value assertions.

## Report-specific audit

- The 12-answer and experiment outputs are internally supported by validated calculations, with the one boundary and store-horizon corrections outstanding.
- The CFO memo does not invent final experimental causality and correctly notes the non-significant conversion/AOV results.
- The CFO memo's lower-basket and refund comparisons are derived from reported values.
- The AI judgment's documented timezone mismatch is an actual implementation issue and explains a real correction.
- The reports should be regenerated after the night boundary and canonical store-night horizon are fixed.

## PASS/FAIL assessment

**FAIL**

Production readiness is blocked because the night boundary is incorrect in current executable logic and the dashboard contribution-margin KPI does not reconcile to the validated analysis. The root-data layout and 56/57 store-night inconsistency must also be corrected before deployment.
