-- Data quality checks for the validated cleaned tables

-- Exact duplicate extra rows are identified in the cleaning audit.
SELECT
    COUNT(*) AS audit_entries,
    SUM(CASE WHEN action = 'removed_exact_duplicate' THEN 1 ELSE 0 END) AS duplicate_rows_removed
FROM transformation_audit;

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
