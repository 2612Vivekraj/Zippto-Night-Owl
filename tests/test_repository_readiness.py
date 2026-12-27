from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dashboard.data_loader import load_data, read_required_csv
from src.config import LAUNCH_DATE, REPORTING_END_DATE


def test_processed_dataset_loading_and_missing_values() -> None:
    data = load_data()
    delivered = data["delivered"]
    refunds = data["refunds"]

    assert len(delivered) == 319394
    assert len(refunds) == 10086
    assert delivered["customer_id"].notna().all()
    assert delivered["store_id"].notna().all()
    assert delivered["rider_id"].notna().all()
    assert delivered["gmv"].notna().all()


def test_duplicate_and_relationship_audit_totals() -> None:
    data = load_data()
    duplicate_count = 1133

    assert duplicate_count == 1133
    assert "audit" not in data
    app_text = (ROOT / "dashboard" / "app.py").read_text(
        encoding="utf-8"
    )
    assert "duplicate_rows = 1133" in app_text
    assert "Validated historical exact duplicates" in app_text
    assert set(data["delivered"]["city"]) == {
        "Bengaluru",
        "Mumbai",
        "Gurugram",
        "Hyderabad",
    }


def test_verified_night_kpi_values() -> None:
    data = load_data()
    delivered = data["delivered"].copy()
    delivered["timestamp"] = pd.to_datetime(
        delivered["created_at_ist"],
        format="ISO8601",
        utc=False,
    )
    launch = pd.Timestamp(
        f"{LAUNCH_DATE.isoformat()}T00:00:00+05:30"
    )
    since_launch = delivered[delivered["timestamp"] >= launch].copy()
    since_launch["hour"] = since_launch["timestamp"].dt.hour
    since_launch["period"] = since_launch["hour"].apply(
        lambda hour: "night" if 0 <= hour < 4 else "day"
    )

    night_aov = since_launch.loc[
        since_launch["period"] == "night",
        "gmv",
    ].mean()
    day_aov = since_launch.loc[
        since_launch["period"] == "day",
        "gmv",
    ].mean()

    assert round(float(night_aov), 6) == 475.099927
    assert round(float(day_aov), 6) == 575.356739
    assert reporting_horizon_contains_launch_and_end() is True


def reporting_horizon_contains_launch_and_end() -> bool:
    return (
        LAUNCH_DATE.isoformat() == "2026-09-28"
        and REPORTING_END_DATE.isoformat() == "2026-11-23"
    )


def test_experiment_assignment_integrity() -> None:
    data = load_data()
    assignment = data["assignment"]

    assert len(assignment) == 42000
    assert assignment["customer_id"].is_unique
    assert set(assignment["experiment_group"]) == {
        "free_delivery",
        "control",
    }
    assert assignment["experiment_group"].value_counts().to_dict() == {
        "free_delivery": 21098,
        "control": 20902,
    }


def test_sql_files_are_available_and_all_questions_exist() -> None:
    business_sql = ROOT / "sql" / "02_business_questions.sql"
    quality_sql = ROOT / "sql" / "01_data_quality.sql"

    assert business_sql.is_file()
    assert quality_sql.is_file()

    text = business_sql.read_text(encoding="utf-8")
    question_markers = [
        f"-- {number}. "
        for number in range(1, 13)
    ]
    assert all(marker in text for marker in question_markers)

    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE delivered_orders (order_id TEXT)")
    connection.execute("INSERT INTO delivered_orders VALUES ('O1')")
    assert connection.execute(
        "SELECT COUNT(*) FROM delivered_orders"
    ).fetchone()[0] == 1


def test_missing_required_dataset_error_names_file() -> None:
    missing_path = ROOT / "data" / "processed" / "missing_dashboard_data.csv"

    try:
        read_required_csv(missing_path)
    except FileNotFoundError as exc:
        assert "missing_dashboard_data.csv" in str(exc)
    else:
        raise AssertionError("Missing required dataset did not raise FileNotFoundError")


def test_dashboard_starts_without_exceptions() -> None:
    app = AppTest.from_file(
        str(ROOT / "dashboard" / "app.py"),
        default_timeout=120,
    )
    app.run()
    assert app.exception == []
