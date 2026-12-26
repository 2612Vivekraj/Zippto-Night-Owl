from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

from src.config import LAUNCH_DATE, REPORTING_END_DATE


def to_python_date(value: date | datetime | pd.Timestamp) -> date:
    if isinstance(value, pd.Timestamp):
        return value.date()
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return pd.Timestamp(value).date()
    except Exception:
        raise TypeError(f"Unsupported date type: {type(value).__name__}")


def is_night_timestamp(timestamp: pd.Timestamp) -> bool:
    hour = timestamp.hour
    return hour >= 0 and hour < 4


def eligible_night_dates(reporting_end: date) -> list[date]:
    current = LAUNCH_DATE
    dates: list[date] = []
    while current <= reporting_end:
        dates.append(current)
        current += timedelta(days=1)
    return dates


def clip_eligible_night_dates(
    start_date: date,
    end_date: date,
) -> list[date]:
    start = max(to_python_date(start_date), LAUNCH_DATE)
    end = min(to_python_date(end_date), REPORTING_END_DATE)
    if end < start:
        return []
    return eligible_night_dates_from_range(start, end)


def eligible_night_dates_from_range(start: date, end: date) -> list[date]:
    dates: list[date] = []
    current = start
    while current <= end:
        dates.append(current)
        current += timedelta(days=1)
    return dates


def selected_calendar_dates(
    start_date: date,
    end_date: date,
    selected_weeks: list[int] | None = None,
    week_anchor: date = date(2026, 8, 3),
) -> list[date]:
    start_date = to_python_date(start_date)
    end_date = to_python_date(end_date)
    week_anchor = to_python_date(week_anchor)
    dates = clip_eligible_night_dates(start_date, end_date)
    if not selected_weeks:
        return dates
    allowed_dates: set[date] = set()
    for week in selected_weeks:
        week = int(str(week))
        week_start = week_anchor + timedelta(days=(week - 1) * 7)
        week_end = week_start + timedelta(days=6)
        allowed_dates.update(
            eligible_night_dates_from_range(
                max(week_start, LAUNCH_DATE),
                min(week_end, REPORTING_END_DATE),
            )
        )
    return [night_date for night_date in dates if night_date in allowed_dates]


def is_night_enabled_store(value: object) -> bool:
    return value is True or str(value).strip().lower() == "true"


def allocated_store_night_cost(
    stores: pd.DataFrame,
    selected_cities: list[str],
    eligible_dates: list[date],
    night_store_cost_per_store_per_night: float,
) -> tuple[float, int]:
    selected_stores = stores.copy()
    if selected_cities:
        selected_stores = selected_stores[selected_stores["city"].isin(selected_cities)]
    night_enabled_store_count = int(
        selected_stores["night_enabled"].apply(is_night_enabled_store).sum()
    )
    total_cost = (
        night_store_cost_per_store_per_night
        * night_enabled_store_count
        * len(eligible_dates)
    )
    return float(total_cost), night_enabled_store_count


def reporting_horizon_from_orders(frames: list[pd.DataFrame]) -> tuple[date, int]:
    latest: pd.Timestamp | None = None
    for frame in frames:
        if "created_at_ist" not in frame.columns:
            continue
        parsed = pd.to_datetime(frame["created_at_ist"], format="ISO8601", utc=False)
        frame_latest = parsed.max()
        if pd.notna(frame_latest) and (latest is None or frame_latest > latest):
            latest = frame_latest
    if latest is None:
        raise ValueError("No valid IST timestamps found")
    reporting_end = latest.normalize().tz_localize(None).date()
    return reporting_end, len(eligible_night_dates(reporting_end))


def net_revenue(gmv: pd.Series, discount: pd.Series, delivery_fee: pd.Series, gross_margin: float) -> pd.Series:
    return gross_margin * (gmv - discount) + delivery_fee


def variable_contribution(
    frame: pd.DataFrame,
    rider_lookup: dict[int, float],
    gross_margin: float,
    packaging_cost: float,
) -> pd.Series:
    return (
        net_revenue(frame["gmv"], frame["discount"], frame["delivery_fee"], gross_margin)
        - frame["hour"].map(rider_lookup)
        - packaging_cost
    )


def contribution_margins(
    delivered: pd.DataFrame,
    rider_lookup: dict[int, float],
    gross_margin: float,
    packaging_cost: float,
    allocated_night_store_cost: float,
) -> dict[str, float | None]:
    if delivered.empty:
        return {
            "night": None,
            "day": None,
            "blended": None,
        }

    frame = delivered.copy()
    frame["hour"] = pd.to_numeric(frame["hour"], errors="coerce")
    frame["gmv"] = pd.to_numeric(frame["gmv"], errors="coerce")
    frame["discount"] = pd.to_numeric(frame["discount"], errors="coerce")
    frame["delivery_fee"] = pd.to_numeric(frame["delivery_fee"], errors="coerce")
    frame["variable_contribution"] = (
        net_revenue(frame["gmv"], frame["discount"], frame["delivery_fee"], gross_margin)
        - frame["hour"].map(rider_lookup)
        - packaging_cost
    )
    frame["period"] = frame["hour"].apply(
        lambda hour: "Night" if 0 <= int(hour) < 4 else "Day"
    )

    night = frame[frame["period"] == "Night"]
    day = frame[frame["period"] == "Day"]
    night_margin = (
        float(night["variable_contribution"].mean())
        - allocated_night_store_cost / len(night)
        if len(night) else None
    )
    day_margin = float(day["variable_contribution"].mean()) if len(day) else None
    blended_margin = float(
        (frame["variable_contribution"].sum() - allocated_night_store_cost)
        / len(frame)
    )
    return {
        "night": night_margin,
        "day": day_margin,
        "blended": blended_margin,
    }
