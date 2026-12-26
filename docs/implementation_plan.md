# Implementation Plan

## Phase 1: Foundation

1. Create the source-staging process that copies source files into `data/raw/` with checksums and without changing originals.
2. Add source contracts for all CSV and JSON files.
3. Add reusable readers and schema declarations.
4. Add configuration for run paths, timezone policy, and output formats.

## Phase 2: Data quality and cleaning

1. Implement duplicate detection and a deterministic, reversible deduplication policy.
2. Implement city canonicalization based only on observed variants:
   - Bengaluru variants: `Bengaluru`, `Bangalore`, `BLR`, `bengaluru `
   - Mumbai variants: `Mumbai`, `mumbai`, `Bombay`
   - Gurugram variants: `Gurugram`, `Gurgaon`, `gurugram`
   - Hyderabad variants: `Hyderabad`, `Hyd`, `hyderabad `
3. Implement timezone parsing and IST derived fields.
4. Implement test-order exclusion and status separation.
5. Implement refund linkage and reconcile delivered/refund populations.
6. Produce and test source-validation reports.

## Phase 3: Analytics model

1. Implement dimension and fact-table builders.
2. Add an hourly rider-cost join.
3. Add store-night cost allocation inputs.
4. Add launch-date, night/day, on-time, repeat-customer, and experiment flags.
5. Implement the 12 questions in `src/analytics/` as separate functions or query units.

## Phase 4: Validation and delivery

1. Unit test readers, cleanups, joins, and metric helpers.
2. Integration-test the complete pipeline against fixtures and source reconciliation totals.
3. Reconcile row counts and foreign-key coverage.
4. Generate the answer table with one row per business question and its query or function reference.
5. Generate the data-quality report and run metadata.
6. Document rerun steps and assumptions.

## Acceptance criteria

- Original source files remain byte-for-byte unchanged.
- Every pipeline rerun is deterministic.
- Raw, intermediate, and processed outputs are isolated by directory and naming convention.
- Every transformation has a test covering at least one edge case.
- Every foreign-key orphan is explicitly reported.
- The answer table contains one answer and its producing query/function for all 12 questions.
- No final business conclusion is produced until source cleaning and reconciliation are complete.
