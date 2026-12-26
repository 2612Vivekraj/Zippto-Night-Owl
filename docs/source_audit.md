# Source Audit

## Scope

The audit covered all CSV and JSON/Markdown sources. The canonical originals are maintained under `data/raw/`; no source file is overwritten by the cleaning pipeline.

| File | Rows | Columns/keys | Size | SHA-256 |
|---|---:|---:|---:|---|
| `orders.csv` | 340249 | 15 | 36,922,116 bytes | `edc4f4fe34450a0651fdc2e34a60a2aca5d440c7de36e5461391f58b191b643a` |
| `customers.csv` | 42000 | 3 | 1,172,579 bytes | `27f8a912c85715843d158ba13d9fd1bff4f69c5de262e88b216a5da3da02323a` |
| `stores.csv` | 28 | 3 | 628 bytes | `1cb786716e2d85a68eefa7f1b2af90df827f821b33f6dbe6423703759534adfc` |
| `riders.csv` | 240 | 2 | 4,094 bytes | `08f1467ad0ae74ebe0b993a83b5646badde1343a4dbf73bbf1af531f36f2bfa9` |
| `experiment_assignment.csv` | 42000 | 3 | 1,260,629 bytes | `93f293de82d980d78f0d2a9793a25604db3c3939819ba5575467c3433e50a721` |
| `cost_rider_by_hour.csv` | 24 | 2 | 208 bytes | `4f8ba6517b8b0ee5b9c973fd2251528237cc6de68f49ccd79a35f2b010ec9340` |
| `cost_sheet.json` | 1 object | 4 keys | 324 bytes | `fc6edd8559a59e517c8d1db386a632f9e3e6b2519b9c3c671a541ebe90a920e7` |
