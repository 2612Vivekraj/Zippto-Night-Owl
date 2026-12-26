# Before-and-After Cleaning Validation

## Data preservation

- Raw files remain under `data/raw/` and were staged by copying the existing source files.
- Staging never deletes or rewrites the original root source files.
- Only exact full-row duplicates are removed.
- Repeated order IDs are not automatically deduplicated.
- Refund rows remain separate and are linked to an original order ID by the `-R` suffix.

## Before-and-after summary

| Metric | Count |
|---|---:|
| raw_rows | 340,249 |
| exact_duplicate_extra_rows | 1,133 |
| repeated_order_id_extra_rows | 3,702 |
| conflicting_repeated_order_id_groups | 2,569 |
| test_orders | 911 |
| cleaned_non_test_rows | 338,205 |
| delivered_orders | 319,394 |
| refund_transactions | 10,086 |
| missing_customer_relationship_rows | 0 |
| missing_store_relationship_rows | 0 |
| missing_rider_relationship_rows | 0 |
| invalid_amount_rows | 0 |
| negative_non_refund_gmv_rows | 0 |
| invalid_delivered_duration_rows | 0 |
| audit_entries | 554,660 |

## Cleaning counts

- UTC timestamps converted to IST: **102,044**
- App timestamps preserved as IST: **237,072**
- City variants normalized: **102,281**
- Test orders quarantined: **911**
- Delivered orders output: **319,394**
- Refund transactions output: **10,086**
- Cancelled orders output: **8,725**

## City mapping

| Raw city | Canonical city | Rows affected | Mapping documented |
|---|---|---:|---|
| BLR | Bengaluru | 11501 | yes |
| Bangalore | Bengaluru | 11578 | yes |
| Bengaluru | Bengaluru | 0 | yes |
| Bombay | Mumbai | 15687 | yes |
| Gurgaon | Gurugram | 9228 | yes |
| Gurugram | Gurugram | 0 | yes |
| Hyd | Hyderabad | 9035 | yes |
| Hyderabad | Hyderabad | 0 | yes |
| Mumbai | Mumbai | 0 | yes |
| bengaluru  | Bengaluru | 11624 | yes |
| gurugram | Gurugram | 9088 | yes |
| hyderabad  | Hyderabad | 9041 | yes |
| mumbai | Mumbai | 15577 | yes |

## Validation checks

| Check | Affected rows | Comparison rows | Interpretation |
|---|---:|---:|---|
| refund_linked_to_delivered_id | 10086 | 10086 | Refund suffix base matches a delivered order ID. |
| refund_unlinked | 0 | 10086 | Refund has no matching delivered base order ID. |
| refund_id_collisions | 0 | 10086 | Refund suffix ID collides with a delivered order ID. |
| missing_customer_relationship_rows | 0 | 338205 | Cleaned rows with no customer dimension match. |
| missing_store_relationship_rows | 0 | 338205 | Cleaned rows with no store dimension match. |
| missing_rider_relationship_rows | 0 | 338205 | Cleaned rows with no rider dimension match. |
| invalid_amount_rows | 0 | 338205 | Cleaned rows with invalid numeric amount fields. |
| invalid_delivered_duration_rows | 0 | 319394 | Delivered rows with missing or negative durations. |

## Raw source hashes

| Source | SHA-256 |
|---|---|
| cost_rider_by_hour.csv | `4f8ba6517b8b0ee5b9c973fd2251528237cc6de68f49ccd79a35f2b010ec9340` |
| cost_sheet.json | `fc6edd8559a59e517c8d1db386a632f9e3e6b2519b9c3c671a541ebe90a920e7` |
| customers.csv | `27f8a912c85715843d158ba13d9fd1bff4f69c5de262e88b216a5da3da02323a` |
| experiment_assignment.csv | `93f293de82d980d78f0d2a9793a25604db3c3939819ba5575467c3433e50a721` |
| orders.csv | `edc4f4fe34450a0651fdc2e34a60a2aca5d440c7de36e5461391f58b191b643a` |
| riders.csv | `08f1467ad0ae74ebe0b993a83b5646badde1343a4dbf73bbf1af531f36f2bfa9` |
| stores.csv | `1cb786716e2d85a68eefa7f1b2af90df827f821b33f6dbe6423703759534adfc` |
