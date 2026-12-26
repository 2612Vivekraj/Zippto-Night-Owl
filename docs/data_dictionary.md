# Data Dictionary

## Raw order data

**File:** `data/raw/orders.csv`

| Column | Type | Description | Quality handling |
|---|---|---|---|
| `order_id` | Text | Source order identifier | Repeated IDs are audited; only exact full-row duplicate extras are removed |
| `customer_id` | Text | Customer identifier | One test identifier is not present in customers |
| `store_id` | Text | Store identifier | No missing store relationships |
| `rider_id` | Text | Rider identifier | No missing rider relationships |
| `city` | Text | Source city label | Canonicalized to Bengaluru, Mumbai, Gurugram or Hyderabad |
| `created_at` | Text/timestamp | Order creation timestamp | UTC `Z` values convert to IST; app timestamps are preserved as IST |
| `source_system` | Text/category | Source recording system | `app` or `legacy_pos` |
| `status` | Text/category | Order status | `DELIVERED`, `REFUNDED` or `CANCELLED` |
| `gmv` | Decimal | Gross merchandise value in INR | Refund GMV is negative |
| `discount` | Decimal | Order discount in INR | Used in contribution calculations |
| `delivery_fee` | Decimal | Delivery fee in INR | Used in contribution calculations |
| `promo_code` | Text/nullable | Applied promotion | Informational |
| `promised_minutes` | Decimal | Promised delivery duration | Used for on-time comparison |
| `delivered_minutes` | Decimal/nullable | Actual delivered duration | Missing for expected cancelled/refunded statuses |
| `is_test` | Boolean text | Test-order flag | True rows are excluded from business calculations |

## Processed delivered orders

**File:** `data/processed/delivered_orders.csv`

The delivered fact includes cleaned source columns plus:

| Column | Description |
|---|---|
| `city_original` | Original source city label |
| `created_at_original` | Original source timestamp |
| `created_at_ist` | Normalized IST timestamp |
| `timestamp_action` | Conversion or preservation action |

The dashboard also derives `hour`, `period`, `date`, `week` and `rider_cost` at runtime.

## Processed refunds

**File:** `data/processed/refund_transactions.csv`

All processed refund rows remain negative-GMV refund records. Additional fields:

| Column | Description |
|---|---|
| `refund_order_id` | Original suffixed refund ID |
| `original_order_id` | Base ID after removing the `-R` suffix |
| `refund_link_status` | Linked or unlinked suffix status |

## Customer dimension

**File:** `data/raw/customers.csv`

| Column | Description |
|---|---|
| `customer_id` | Unique customer identifier |
| `city` | Canonical customer city |
| `signup_date` | Customer signup date |

## Store dimension

**File:** `data/raw/stores.csv`

| Column | Description |
|---|---|
| `store_id` | Unique store identifier |
| `city` | Canonical store city |
| `night_enabled` | Whether the store participates in night operations |

## Rider dimension

**File:** `data/raw/riders.csv`

| Column | Description |
|---|---|
| `rider_id` | Unique rider identifier |
| `city` | Canonical rider city |

## Experiment assignment

**File:** `data/raw/experiment_assignment.csv`

| Column | Description |
|---|---|
| `customer_id` | Customer assigned to the experiment |
| `experiment_group` | `free_delivery` or `control` |
| `assigned_at` | Assignment date |

## Hourly rider cost

**File:** `data/raw/cost_rider_by_hour.csv`

| Column | Description |
|---|---|
| `hour` | Order hour from 0 through 23 |
| `rider_cost_per_order` | Rider cost assigned to that hour |

## Cost configuration

**File:** `data/raw/cost_sheet.json`

| Key | Value | Use |
|---|---:|---|
| `gross_margin_on_goods` | 22% | Applied to GMV minus discount |
| `packaging_cost_per_order` | INR 7 | Subtracted per delivered order |
| `night_store_cost_per_store_per_night_inr` | INR 2,300 | Allocated across eligible night-enabled store-nights |

## Common analytical definitions

| Definition | Rule |
|---|---|
| Night | 00:00:00 through 03:59:59 IST |
| Day | Every order outside hours 0–3 |
| Since launch | 28 September 2026, 00:00 IST or later |
| Reporting horizon end | 23 November 2026 |
| Eligible launch nights | 57 inclusive calendar nights |
| Night-enabled stores | 16 of 28 stores |
| Net GMV | Delivered GMV minus absolute refund GMV |
| On-time | Delivered minutes are less than or equal to promised minutes |
| Night repeat customer | Two or more night orders since launch |

