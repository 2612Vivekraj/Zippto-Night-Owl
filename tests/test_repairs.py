from __future__ import annotations

import sqlite3
import sys
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.cleaning import clean_orders, normalize_timestamp
from src.economics import eligible_night_dates, is_night_timestamp, reporting_horizon_from_orders


def test_night_boundary_including_midnight_and_excluding_four() -> None:
    for hour in [0, 1, 2, 3]:
        assert is_night_timestamp(pd.Timestamp(f"2026-09-28 {hour:02d}:00:00+05:30"))
    assert not is_night_timestamp(pd.Timestamp("2026-09-28 04:00:00+05:30"))
    assert not is_night_timestamp(pd.Timestamp("2026-09-28 04:01:00+05:30"))


def test_utc_to_ist_and_app_ist_preservation() -> None:
    legacy, legacy_action = normalize_timestamp({
        "created_at": "2026-08-24T13:17:47Z",
        "source_system": "legacy_pos",
    })
    assert legacy.startswith("2026-08-24T18:47:47+05:30")
    assert legacy_action == "utc_converted_to_ist"

    app, app_action = normalize_timestamp({
        "created_at": "2026-11-10 18:02:19",
        "source_system": "app",
    })
    assert app.startswith("2026-11-10T18:02:19+05:30")
    assert app_action == "existing_app_timestamp_preserved_as_ist"


def test_exact_duplicate_only_is_removed_and_repeated_id_is_preserved() -> None:
    base = {
        "order_id": "O1",
        "customer_id": "C1",
        "store_id": "S1",
        "rider_id": "R1",
        "city": "Mumbai",
        "created_at": "2026-09-28 01:00:00",
        "source_system": "app",
        "status": "DELIVERED",
        "gmv": "100",
        "discount": "0",
        "delivery_fee": "15",
        "promo_code": "",
        "promised_minutes": "10",
        "delivered_minutes": "9",
        "is_test": "False",
    }
    conflicting = dict(base)
    conflicting["gmv"] = "101"
    cleaned, delivered, refunds, cancelled, test, audit, counts = clean_orders([base, dict(base), conflicting])
    assert counts["exact_duplicate_extra_rows"] == 1
    assert len(delivered) == 2
    assert len(cleaned) == 2
    assert any(row["action"] == "removed_exact_duplicate" for row in audit)


def test_zero_order_store_nights_are_counted() -> None:
    dates = eligible_night_dates(date(2026, 11, 23))
    assert len(dates) == 57
    assert dates[0] == date(2026, 9, 28)
    assert dates[-1] == date(2026, 11, 23)


def test_reporting_horizon_uses_latest_valid_ist_timestamp() -> None:
    cleaned = pd.read_csv(ROOT / "data" / "processed" / "cleaned_orders.csv")
    reporting_end, nights = reporting_horizon_from_orders([cleaned])
    assert reporting_end == date(2026, 11, 23)
    assert nights == 57


def test_sql_python_night_and_store_reconciliation() -> None:
    delivered = pd.read_csv(ROOT / "data" / "processed" / "delivered_orders.csv")
    cleaned = pd.read_csv(ROOT / "data" / "processed" / "cleaned_orders.csv")
    refunds = pd.read_csv(ROOT / "data" / "processed" / "refund_transactions.csv")
    stores = pd.read_csv(ROOT / "data" / "processed" / "stores.csv")

    for frame in (delivered, cleaned, refunds):
        frame["timestamp"] = pd.to_datetime(frame["created_at_ist"], format="ISO8601", utc=False)

    launch = pd.Timestamp("2026-09-28T00:00:00+05:30")
    delivered_since = delivered[delivered["timestamp"] >= launch].copy()
    delivered_since["hour"] = delivered_since["timestamp"].dt.hour
    delivered_since["period"] = delivered_since["hour"].apply(
        lambda hour: "night" if 0 <= hour < 4 else "day"
    )
    night_count = int(delivered_since["period"].eq("night").sum())
    night_enabled_stores = int(
        stores["night_enabled"].apply(
            lambda value: value is True or str(value).strip().lower() == "true"
        ).sum()
    )
    _, nights = reporting_horizon_from_orders([cleaned, refunds, delivered])

    connection = sqlite3.connect(":memory:")
    delivered.to_sql("delivered_orders", connection, index=False, if_exists="replace")
    cleaned.to_sql("cleaned_orders", connection, index=False, if_exists="replace")
    stores.to_sql("stores", connection, index=False, if_exists="replace")

    sql = """
    SELECT COUNT(*),
           SUM(CASE WHEN CAST(substr(created_at_ist,12,2) AS INTEGER) >= 0
                         AND CAST(substr(created_at_ist,12,2) AS INTEGER) < 4 THEN 1 ELSE 0 END)
    FROM delivered_orders
    WHERE created_at_ist >= '2026-09-28T00:00:00+05:30'
    """
    sql_count, sql_night = connection.execute(sql).fetchone()
    assert int(sql_count) == len(delivered_since)
    assert int(sql_night) == night_count

    assert night_enabled_stores == 16
    assert nights == 57
    total_store_cost = 2300.0 * night_enabled_stores * nights
    assert total_store_cost == 2_097_600.0


def test_dashboard_kpis_reconcile_to_validated_answers() -> None:
    delivered = pd.read_csv(ROOT / "data" / "processed" / "delivered_orders.csv")
    delivered["timestamp"] = pd.to_datetime(delivered["created_at_ist"], format="ISO8601", utc=False)
    delivered["gmv"] = pd.to_numeric(delivered["gmv"], errors="coerce")
    launch = pd.Timestamp("2026-09-28T00:00:00+05:30")
    since_launch = delivered[delivered["timestamp"] >= launch].copy()
    since_launch["hour"] = since_launch["timestamp"].dt.hour
    since_launch["period"] = since_launch["hour"].apply(
        lambda hour: "night" if 0 <= hour < 4 else "day"
    )
    assert int(len(delivered)) == 319394
    assert round(float(since_launch.loc[since_launch["period"] == "night", "gmv"].mean()), 6) == 475.099927
    assert round(float(since_launch.loc[since_launch["period"] == "day", "gmv"].mean()), 6) == 575.356739
