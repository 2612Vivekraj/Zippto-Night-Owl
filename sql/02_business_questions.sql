-- Zippto Night Owl: 12 business questions
-- Night is 00:00 through before 04:00 IST (hours 0-3). Since launch is 2026-09-28 00:00:00 IST.

-- 1. Cleaned delivered orders across all 16 weeks.
SELECT COUNT(*) AS cleaned_delivered_orders
FROM delivered_orders;

-- 2. Net GMV by city since launch. Refund GMV is negative and reduces GMV.
SELECT
    city,
    ROUND(SUM(gmv), 2) AS net_gmv_inr,
    RANK() OVER (ORDER BY SUM(gmv) DESC) AS rank_desc
FROM (
    SELECT city, gmv
    FROM delivered_orders
    WHERE created_at_ist >= '2026-09-28T00:00:00+05:30'
    UNION ALL
    SELECT city, gmv
    FROM refund_transactions
    WHERE created_at_ist >= '2026-09-28T00:00:00+05:30'
      AND refund_link_status = 'linked_suffix'
)
GROUP BY city
ORDER BY net_gmv_inr DESC;

-- 3. Night order share since launch.
SELECT
    ROUND(100.0 * SUM(CASE WHEN CAST(substr(created_at_ist, 12, 2) AS INTEGER) >= 0
                            AND CAST(substr(created_at_ist, 12, 2) AS INTEGER) < 4 THEN 1 ELSE 0 END)
          / COUNT(*), 6) AS night_order_share_pct
FROM delivered_orders
WHERE created_at_ist >= '2026-09-28T00:00:00+05:30';

-- 4. Night and day average order value since launch.
SELECT
    CASE WHEN CAST(substr(created_at_ist, 12, 2) AS INTEGER) >= 0
              AND CAST(substr(created_at_ist, 12, 2) AS INTEGER) < 4 THEN 'night' ELSE 'day' END AS period,
    ROUND(AVG(gmv), 6) AS average_order_value_inr
FROM delivered_orders
WHERE created_at_ist >= '2026-09-28T00:00:00+05:30'
GROUP BY period;

-- 5. Night and day on-time percentage since launch.
SELECT
    CASE WHEN CAST(substr(created_at_ist, 12, 2) AS INTEGER) >= 0
              AND CAST(substr(created_at_ist, 12, 2) AS INTEGER) < 4 THEN 'night' ELSE 'day' END AS period,
    ROUND(100.0 * SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) / COUNT(*), 6) AS on_time_pct
FROM delivered_orders
WHERE created_at_ist >= '2026-09-28T00:00:00+05:30'
  AND delivered_minutes IS NOT NULL
GROUP BY period;

-- 6. Night and day contribution margin per order since launch.
-- Net revenue = 22% of (GMV - discount) + delivery fee.
-- Night store cost is derived from enabled stores and the launch-to-reporting-horizon calendar.
WITH cfg(gross_margin, packaging_cost, night_store_cost) AS (
    VALUES (0.22, 7.0, 2300.0)
),
horizon AS (
    SELECT
        CAST(julianday(substr(MAX(created_at_ist), 1, 10)) - julianday('2026-09-28') AS INTEGER) + 1 AS eligible_nights
    FROM cleaned_orders
),
store_params AS (
    SELECT COUNT(*) AS night_enabled_stores
    FROM stores
    WHERE night_enabled = 1
       OR LOWER(CAST(night_enabled AS TEXT)) = 'true'
),
ordered AS (
    SELECT d.*,
           CASE WHEN CAST(substr(created_at_ist, 12, 2) AS INTEGER) >= 0
                     AND CAST(substr(created_at_ist, 12, 2) AS INTEGER) < 4 THEN 'night' ELSE 'day' END AS period,
           CAST(substr(created_at_ist, 12, 2) AS INTEGER) AS order_hour
    FROM delivered_orders d
    WHERE created_at_ist >= '2026-09-28T00:00:00+05:30'
),
costed AS (
    SELECT o.*,
           0.22 * (gmv - discount) + delivery_fee - packaging_cost
           - COALESCE((SELECT rider_cost_per_order FROM rider_cost_by_hour WHERE hour = order_hour), 0) AS variable_margin
    FROM ordered o, cfg
)
SELECT
    period,
    ROUND(AVG(variable_margin) - CASE WHEN period = 'night' THEN
        (2300.0 * (SELECT night_enabled_stores FROM store_params)
         * (SELECT eligible_nights FROM horizon))
        / (SELECT COUNT(*) FROM costed WHERE period = 'night')
    ELSE 0 END, 6) AS contribution_margin_per_order_inr
FROM costed
GROUP BY period;

-- 7. City with the most negative contribution margin per night order since launch.
WITH horizon AS (
    SELECT
        CAST(julianday(substr(MAX(created_at_ist), 1, 10)) - julianday('2026-09-28') AS INTEGER) + 1 AS eligible_nights
    FROM cleaned_orders
),
night_orders AS (
    SELECT d.*,
           CAST(substr(created_at_ist, 12, 2) AS INTEGER) AS order_hour
    FROM delivered_orders d
    WHERE created_at_ist >= '2026-09-28T00:00:00+05:30'
      AND CAST(substr(created_at_ist, 12, 2) AS INTEGER) >= 0
      AND CAST(substr(created_at_ist, 12, 2) AS INTEGER) < 4
),
city_margin AS (
    SELECT
        city,
        AVG(0.22 * (gmv - discount) + delivery_fee - 7.0
            - COALESCE((SELECT rider_cost_per_order FROM rider_cost_by_hour WHERE hour = order_hour), 0)) AS average_variable_margin
    FROM night_orders
    GROUP BY city
)
SELECT city, ROUND(average_variable_margin -
    (2300.0
     * (SELECT COUNT(*) FROM stores s
        WHERE (s.night_enabled = 1
               OR LOWER(CAST(s.night_enabled AS TEXT)) = 'true')
          AND s.city = city_margin.city)
     * (SELECT eligible_nights FROM horizon))
    / (SELECT COUNT(*) FROM night_orders WHERE night_orders.city = city_margin.city), 6) AS night_contribution_margin_per_order_inr
FROM city_margin
ORDER BY night_contribution_margin_per_order_inr ASC
LIMIT 1;

-- 8. Night repeat rate since launch.
WITH night_customers AS (
    SELECT customer_id, COUNT(*) AS night_order_count
    FROM delivered_orders
    WHERE created_at_ist >= '2026-09-28T00:00:00+05:30'
      AND CAST(substr(created_at_ist, 12, 2) AS INTEGER) >= 0
      AND CAST(substr(created_at_ist, 12, 2) AS INTEGER) < 4
    GROUP BY customer_id
)
SELECT
    ROUND(100.0 * SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) / COUNT(*), 6) AS night_repeat_rate_pct
FROM night_customers;

-- 9. Refund rate = refunded GMV / delivered GMV by period since launch.
WITH delivered AS (
    SELECT
        CASE WHEN CAST(substr(created_at_ist, 12, 2) AS INTEGER) >= 0
              AND CAST(substr(created_at_ist, 12, 2) AS INTEGER) < 4 THEN 'night' ELSE 'day' END AS period,
        gmv
    FROM delivered_orders
    WHERE created_at_ist >= '2026-09-28T00:00:00+05:30'
),
refund AS (
    SELECT
        CASE WHEN CAST(substr(created_at_ist, 12, 2) AS INTEGER) >= 0
              AND CAST(substr(created_at_ist, 12, 2) AS INTEGER) < 4 THEN 'night' ELSE 'day' END AS period,
        gmv AS refunded_gmv
    FROM refund_transactions
    WHERE created_at_ist >= '2026-09-28T00:00:00+05:30'
      AND refund_link_status = 'linked_suffix'
),
totals AS (
    SELECT period, SUM(gmv) AS delivered_gmv
    FROM delivered
    GROUP BY period
),
refund_totals AS (
    SELECT period, ABS(SUM(refunded_gmv)) AS refunded_gmv
    FROM refund
    GROUP BY period
)
SELECT
    totals.period,
    ROUND(100.0 * refund_totals.refunded_gmv / totals.delivered_gmv, 6) AS refund_rate_pct
FROM totals
JOIN refund_totals USING (period);

-- 10. Duplicate order rows removed.
WITH exact_row_counts AS (
    SELECT COUNT(*) AS row_count
    FROM raw_orders
    GROUP BY
        order_id, customer_id, store_id, rider_id, city,
        created_at, source_system, status, gmv, discount,
        delivery_fee, promo_code, promised_minutes,
        delivered_minutes, is_test
)
SELECT SUM(CASE WHEN row_count > 1 THEN row_count - 1 ELSE 0 END)
       AS duplicate_order_rows_removed
FROM exact_row_counts;

-- 11. Raw rows stamped in UTC.
SELECT COUNT(*) AS raw_utc_timestamp_rows
FROM raw_orders
WHERE created_at LIKE '%Z';

-- 12. Night orders per assigned experiment user and percentage lift.
WITH night_counts AS (
    SELECT experiment_group,
           COUNT(*) AS night_orders
    FROM delivered_orders d
    JOIN experiment_assignment e USING (customer_id)
    WHERE d.created_at_ist >= '2026-09-28T00:00:00+05:30'
      AND CAST(substr(d.created_at_ist, 12, 2) AS INTEGER) >= 0
      AND CAST(substr(d.created_at_ist, 12, 2) AS INTEGER) < 4
    GROUP BY experiment_group
),
assigned_counts AS (
    SELECT experiment_group, COUNT(*) AS assigned_users
    FROM experiment_assignment
    GROUP BY experiment_group
),
per_user AS (
    SELECT a.experiment_group,
           1.0 * COALESCE(n.night_orders, 0) / a.assigned_users AS night_orders_per_assigned_user
    FROM assigned_counts a
    LEFT JOIN night_counts n USING (experiment_group)
),
pivot AS (
    SELECT
        MAX(CASE WHEN experiment_group = 'free_delivery' THEN night_orders_per_assigned_user END) AS free_delivery,
        MAX(CASE WHEN experiment_group = 'control' THEN night_orders_per_assigned_user END) AS control
    FROM per_user
)
SELECT
    ROUND(free_delivery, 6) AS free_delivery_night_orders_per_assigned_user,
    ROUND(control, 6) AS control_night_orders_per_assigned_user,
    ROUND(100.0 * (free_delivery / control - 1), 6) AS lift_pct
FROM pivot;
