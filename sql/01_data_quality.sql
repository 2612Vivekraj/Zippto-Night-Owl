-- Data quality checks for the validated cleaned tables

-- Exact duplicate extra rows are derived from all source columns.
WITH exact_row_counts AS (
    SELECT COUNT(*) AS row_count
    FROM raw_orders
    GROUP BY
        order_id, customer_id, store_id, rider_id, city,
        created_at, source_system, status, gmv, discount,
        delivery_fee, promo_code, promised_minutes,
        delivered_minutes, is_test
)
SELECT
    SUM(CASE WHEN row_count > 1 THEN row_count - 1 ELSE 0 END)
        AS duplicate_rows_removed
FROM exact_row_counts;

-- All repeated order IDs, without treating repeats as automatic duplicates.
SELECT
    order_id,
    COUNT(*) AS raw_row_count
FROM raw_orders
WHERE order_id IN (
    SELECT order_id
    FROM raw_orders
    GROUP BY order_id
    HAVING COUNT(*) > 1
)
GROUP BY order_id
HAVING COUNT(*) > 1;

-- Refunded transactions must remain separate from delivered orders.
SELECT
    COUNT(*) AS refund_transactions,
    SUM(CASE WHEN original_order_id IN (SELECT order_id FROM delivered_orders) THEN 1 ELSE 0 END) AS linked_refunds
FROM refund_transactions;

-- Relationship validation.
SELECT
    SUM(CASE WHEN customer_id NOT IN (SELECT customer_id FROM customers) THEN 1 ELSE 0 END) AS missing_customer_rows,
    SUM(CASE WHEN store_id NOT IN (SELECT store_id FROM stores) THEN 1 ELSE 0 END) AS missing_store_rows,
    SUM(CASE WHEN rider_id NOT IN (SELECT rider_id FROM riders) THEN 1 ELSE 0 END) AS missing_rider_rows
FROM cleaned_orders;

-- UTC timestamp evidence in the original source.
SELECT COUNT(*) AS raw_utc_timestamp_rows
FROM raw_orders
WHERE created_at LIKE '%Z';
