# Data Quality Report

## Scope and safeguards

- Original order rows: **340,249**
- Raw source files were read only and were not modified.
- No UTC-to-IST conversion was inferred or applied.
- Test orders and relationship orphans are quarantined for relevant calculations only.
- Refund rows are retained as valid negative-GMV business records.

## Issue summary

| Issue | Original row count | Affected rows | Cleaning decision | Reason | Rows remaining after cleaning |
| --- | --- | --- | --- | --- | --- |
| Exact duplicate rows | 340249 | 1133 | Exclude extra occurrences from the analytics fact table; retain the first occurrence only after a row-level hash/deduplication review. | The source contains no audit key to prove which duplicate occurrence is authoritative. First-occurrence retention prevents silent loss of distinct business records, but must be approved before an answer is calculated. | 339116 |
| Repeated order IDs | 340249 | 3702 | Flag all repeated IDs. Only remove an exact duplicate copy; do not deduplicate conflicting records until an authoritative refund/original linkage rule is verified. | Repeated IDs may represent legitimate refund suffixes or source duplication, while conflicting records could indicate data-integrity defects. | 339116 |
| Conflicting repeated-ID records | 340249 | 5138 | Quarantine conflicting groups for manual or rule-based reconciliation; do not silently drop or merge them. | 2569 repeated-ID groups contain unequal full records. | 335111 |
| Inconsistent city spellings | 340249 | 102359 | Canonicalize observed variants using the evidence-based mapping; preserve raw city values and unmapped values. | Observed variants map to four canonical cities. Unmapped city labels: none. | 340249 |
| UTC versus IST timestamps | 340249 | 340249 | For Z suffixed values, parse as UTC and retain the UTC value and a separate normalized UTC field. For timezone-naive values, do not guess UTC or IST; preserve them as timezone-naive pending source-confirmed timezone rules. | 102224 rows explicitly end in Z; 238025 rows are timezone-naive. Evidence differs by `source_system`. | 340249 |
| Invalid timestamps | 340249 | 0 | Quarantine invalid timestamps from time-dependent analytics; do not convert or infer a timestamp. | Invalid timestamps cannot be parsed by ISO timestamp evidence. | 340249 |
| Missing timestamps | 340249 | 0 | Exclude missing timestamps only from time-dependent calculations; retain their rows in non-temporal aggregates. | A missing timestamp has no defensible launch or night/day classification. | 340249 |
| Test orders | 340249 | 917 | Quarantine test orders from business-answer calculations, retain in raw and quality reports. | `is_test=True` is explicit. Unknown test flags: none. | 339332 |
| Refund rows with negative GMV | 340249 | 10128 | Preserve negative refund GMV as refund records; never exclude them from net-GMV/refund calculations unless a separate delivered-only population is required. | 10128 REFUNDED rows were found; 10128 have negative GMV and 0 do not. | 340249 |
| Missing customer/store/rider relationships | 340249 | 917 | Leave records intact and report relationship orphans: customer, store, and rider separately. Exclude an order only from metrics requiring the missing relationship. | Missing customer references: ['C_TEST_QA'] (917 rows); missing stores: none (0 rows); missing riders: none (0 rows). | 339332 |
| Invalid amounts and delivery durations | 340249 | 0 | Reject nonnumeric/negative invalid values from corresponding metric calculations, retain negative REFUNDED GMV, and preserve status-appropriate missing durations. | gmv invalid=0, negative GMV outside REFUNDED=0; discount invalid/negative=0/0; delivery_fee invalid/negative=0/0; promised invalid=0; delivered invalid/negative/>10080 minutes=0/0/0; missing delivered_minutes=8793 CANCELLED and 10128 REFUNDED. | 340249 |
| Missing delivered durations | 340249 | 18921 | Preserve missing durations for CANCELLED and REFUNDED rows because status evidence explains them; exclude missing durations from delivered-time/on-time calculations. | Missing delivered_minutes is expected by status in 8,793 CANCELLED rows and 10,128 REFUNDED rows. | 321328 |

## Repeated-ID detail

- Repeated-ID groups: **3,702**
- Repeated-ID extra rows: **3,702**
- Conflicting repeated-ID groups: **2,569**
- Rows in conflicting repeated-ID groups: **5,138**
- Exact duplicate extra rows: **1,133**
- Exact duplicate row values: **1,133**

## Timestamp evidence

- UTC `Z` suffix: **102,224**
- Timezone-naive: **238,025**
- Invalid: **0**
- Missing: **0**

Timestamp classification by `source_system`:

| source_system | UTC Z | Timezone naive | Invalid | Missing |
| --- | --- | --- | --- | --- |
| app | 0 | 238025 | 0 | 0 |
| legacy_pos | 102224 | 0 | 0 | 0 |

## City evidence

| Raw city | Canonical city | Rows |
| --- | --- | --- |
| BLR | Bengaluru | 11501 |
| Bangalore | Bengaluru | 11578 |
| Bengaluru | Bengaluru | 80300 |
| Bombay | Mumbai | 15687 |
| Gurgaon | Gurugram | 9228 |
| Gurugram | Gurugram | 42640 |
| Hyd | Hyderabad | 9035 |
| Hyderabad | Hyderabad | 42111 |
| Mumbai | Mumbai | 72839 |
| bengaluru  | Bengaluru | 11624 |
| gurugram | Gurugram | 9088 |
| hyderabad  | Hyderabad | 9041 |
| mumbai | Mumbai | 15577 |

## Relationship evidence

- Missing customer IDs: **['C_TEST_QA']** (917 rows)
- Missing store IDs: **none** (0 rows)
- Missing rider IDs: **none** (0 rows)

## Amount and duration evidence

- Invalid GMV values: **0**
- Negative GMV outside REFUNDED status: **0**
- Invalid discounts: **0**
- Negative discounts: **0**
- Invalid delivery fees: **0**
- Negative delivery fees: **0**
- Invalid promised durations: **0**
- Invalid delivered durations: **0**
- Negative delivered durations: **0**
- Delivered durations above 10,080 minutes: **0**
- Missing delivered durations: **18,921**
- Missing durations by status: CANCELLED **8,793**, REFUNDED **10,128**

## Source hashes

| Source file | SHA-256 |
| --- | --- |
| README.md | a26302af0458a483b89f3dcfd8d970adb097de0d5f43f3168236ec2bae2c2107 |
| cost_rider_by_hour.csv | 4f8ba6517b8b0ee5b9c973fd2251528237cc6de68f49ccd79a35f2b010ec9340 |
| cost_sheet.json | fc6edd8559a59e517c8d1db386a632f9e3e6b2519b9c3c671a541ebe90a920e7 |
| customers.csv | 27f8a912c85715843d158ba13d9fd1bff4f69c5de262e88b216a5da3da02323a |
| orders.csv | edc4f4fe34450a0651fdc2e34a60a2aca5d440c7de36e5461391f58b191b643a |
| questions.md | 00086bce216f9d1130a5c4f2372d775cd55ba052fcbadc2dd8e53bb87b83d042 |
| riders.csv | 08f1467ad0ae74ebe0b993a83b5646badde1343a4dbf73bbf1af531f36f2bfa9 |
| stores.csv | 1cb786716e2d85a68eefa7f1b2af90df827f821b33f6dbe6423703759534adfc |
