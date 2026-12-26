# Final Submission Audit

**Audit date:** 26 December 2026  
**Scope:** Raw and processed data, cleaning pipeline, SQL, Python analytics, experiment analysis, dashboard, tests, reports, documentation, and dependencies.

## 1. Project Verification Summary

**Overall readiness:** READY WITH DOCUMENTED RISKS

The project is internally reproducible and the validated business outputs reconcile across the cleaning pipeline, independent Python calculations, executable SQL, dashboard KPIs, and the existing reports.

No original source dataset was deleted or rewritten. Raw sources remain under `data/raw/`, processed outputs under `data/processed/`, and reports under `reports/`.

## 2. Tests and Executable Validation

| Check | Result |
|---|---|
| Complete pytest suite | PASS: 23 tests passed |
| Cleaning pipeline | PASS |
| 12-answer Python/SQL reconciliation | PASS |
| Data-quality SQL: 5 statements | PASS |
| Experiment report regeneration | PASS |
| Dependency lint: Ruff | 112 style findings; no analytical runtime failure |
| Live Streamlit smoke test | PASS |

The Ruff findings are primarily existing style debt: import ordering, unused imports, unnecessary dict calls, and unused locals. They do not indicate a data or runtime defect.

## 3. Data Validation Results

| Metric | Verified result |
|---|---:|
| Raw order rows | 340,249 |
| Cleaned non-test rows | 338,205 |
| Delivered orders | 319,394 |
| Refund transactions | 10,086 |
| Cancelled orders | 8,725 |
| Exact duplicate extra rows removed | 1,133 |
| Test orders quarantined | 911 |
| UTC timestamps converted to IST | 102,044 |
| App timestamps preserved as IST | 237,072 |
| Missing customer relationships | 0 |
| Missing store relationships | 0 |
| Missing rider relationships | 0 |
| Invalid delivered durations | 0 |
| Invalid amount rows | 0 |

The status partition reconciles:

`319,394 delivered + 10,086 refunds + 8,725 cancelled = 338,205 cleaned non-test rows`

All 10,086 processed refund suffix IDs link to a delivered base order. No refund ID collides with a delivered order ID.

### Timestamp and night boundary

- UTC `Z` timestamps are converted to IST.
- Timezone-naive app timestamps are explicitly preserved as IST.
- Night is `00:00:00` through `03:59:59` IST, corresponding to hours `0 <= hour < 4`.
- 04:00:00 is day, not night.
- The corrected night boundary is implemented in SQL, Python, dashboard filtering, tests, and reporting labels.

### Store-night cost

- Launch date: 28 September 2026
- Reporting horizon end: 23 November 2026
- Eligible calendar nights: 57
- Night-enabled stores: 16
- Cost per store-night: INR 2,300
- Total fixed store-night cost: `16 × 57 × 2,300 = INR 2,097,600`

## 4. Analytical Consistency

All 12 original business questions were regenerated and reconciled through independent Python and executable SQL.

| Verified output | Result |
|---|---:|
| Net GMV: Bengaluru | INR 32,366,589.84 |
| Net GMV: Mumbai | INR 29,372,372.42 |
| Net GMV: Gurugram | INR 17,152,475.89 |
| Net GMV: Hyderabad | INR 16,942,759.58 |
| Night order share | 16.890329% |
| Night average order value | INR 475.099927 |
| Day average order value | INR 575.356739 |
| Night on-time percentage | 80.297649% |
| Day on-time percentage | 66.569056% |
| Night contribution margin | -INR 22.230519 per night order |
| Day contribution margin | INR 97.186891 per day order |
| Most negative night-margin city | Hyderabad |
| Hyderabad night margin | -INR 53.180767 |
| Night repeat rate | 85.805085% |
| Night refund rate | 3.717257% |
| Day refund rate | 1.661386% |
| Raw UTC rows | 102,224 |
| Free delivery orders per assigned user | 0.752394 |
| Control orders per assigned user | 0.655009 |
| Orders-per-user relative lift | 14.867657% |

## 5. Experiment Validation

The randomized-unit analysis was customer-level, not order-level.

| Result | Verified value |
|---|---:|
| Free-delivery assigned users | 21,098 |
| Control assigned users | 20,902 |
| Free-delivery converters | 4,542 |
| Control converters | 4,426 |
| Free-delivery conversion | 21.528107% |
| Control conversion | 21.175007% |
| Conversion absolute difference | 0.3531 percentage points |
| Conversion relative lift | 1.667531% |
| Conversion p-value | 0.3772794577 |
| Conversion 95% CI | [-0.004307, 0.011369] |
| City balance chi-square p-value | 0.4924894781 |
| Orders-per-user Welch p-value | 1.684730547e-10 |
| Orders-per-user lift bootstrap 95% CI | [9.941022%, 19.771488%] |

The conversion and AOV outcomes are not statistically distinguished from no effect. Orders per assigned user and ordering frequency among converters are statistically significant, with customer-level aggregation used to avoid treating repeated orders as independent users.

Limitations remain:

- Randomization balance supports, but does not prove, perfect randomization.
- Contribution margin per assigned user uses an allocated fixed store-night cost and is not fully attributable customer profit.
- AOV among converters can be affected by conversion selection.
- Week-by-week analyses are exploratory and not multiplicity-adjusted.
- No external covariate or post-exposure confounder data is available.

## 6. Dashboard Verification

All six navigation sections were tested in the live Streamlit app:

1. Executive Overview
2. Unit Economics
3. City Performance
4. Customer Analytics
5. Experiment Analysis
6. Data Quality

Each section:

- Rendered six Plotly chart nodes.
- Returned no Streamlit exception.
- Displayed the correct section heading.
- Used the sidebar navigation without duplicate navigation controls.

Global city, week, reporting-period, hour-band, and experiment filters remain present and functional. The live dashboard shows reconciled executive values, including 175,041 delivered orders for the launch-period/default reporting view and the 16.89% night-order share.

The dashboard should continue to present night and day contribution separately. Filtered store-cost allocation remains a presentation KPI and must not replace the validated 57-night, 16-store 12-answer result.

## 7. Structure Audit

The project structure is adequate for final submission:

- Raw sources: `data/raw/`
- Processed facts and dimensions: `data/processed/`
- Reproducible cleaning and analytics: `src/`, `scripts/`
- SQL definitions: `sql/`
- Tests: `tests/`
- Dashboard: `dashboard/`
- Verified reports: `reports/`
- Documentation: `docs/`

The `.venv/` directory and generated caches are local environment artifacts. They are not analytical source files and should normally be excluded from submission by a repository ignore configuration.

## 8. Remaining Risks

1. **Filtered fixed-cost presentation:** Dashboard filtered contribution metrics use the selected city/date/week and allocated store cost. Judges should distinguish these from canonical 12-answer margins.
2. **Lint debt:** 112 Ruff findings remain, mostly style-level.
3. **Documentation drift:** Historical audit files and repair logs describe the earlier pre-repair state and remain useful evidence, but the regenerated reports and source code are the final operational authority.
4. **Causal scope:** Experiment conversion and AOV findings are uncertain; only the customer-level orders/per-user effects are strongly significant.
5. **Lint cleanup:** Style-only Ruff findings remain; the analytical runtime and tests are passing.

## 9. Files Changed During Final Audit

- `questions.md`
- `dashboard/app.py`
- `dashboard/data_loader.py`
- `dashboard/README.md`
- `src/analysis.py`
- `src/experiment.py`
- `sql/02_business_questions.sql`
- `tests/test_dashboard.py`
- `docs/source_audit.md`
- `docs/architecture.md`
- Regenerated processed data and reports under `data/processed/` and `reports/`
- Added `reports/final_submission_audit.md`

No original raw dataset was deleted or changed.

## Final Submission Readiness

**PASS WITH DOCUMENTED RISKS**

The project has reproducible cleaning, reconciled 12-answer analytics, a valid customer-level experiment analysis, passing tests, executable SQL, and a functioning six-section dashboard. Remaining items are presentation scope, lint cleanup, and repository packaging rather than calculation or runtime blockers.
