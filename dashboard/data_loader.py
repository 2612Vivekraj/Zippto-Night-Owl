from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st
from datetime import date


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"
LAUNCH = pd.Timestamp("2026-09-28T00:00:00+05:30")
DATA_START = pd.Timestamp("2026-08-03T00:00:00+05:30")


@st.cache_data(show_spinner=False)
def load_data() -> dict[str, pd.DataFrame]:
    delivered = pd.read_csv(PROCESSED / "delivered_orders.csv")
    cleaned = pd.read_csv(PROCESSED / "cleaned_orders.csv")
    refunds = pd.read_csv(PROCESSED / "refund_transactions.csv")
    cancelled = pd.read_csv(PROCESSED / "cancelled_orders.csv")
    customers = pd.read_csv(PROCESSED / "customers.csv")
    stores = pd.read_csv(PROCESSED / "stores.csv")
    assignment = pd.read_csv(PROCESSED / "experiment_assignment.csv")
    rider_cost = pd.read_csv(RAW / "cost_rider_by_hour.csv")
    audit = pd.read_csv(PROCESSED / "transformation_audit.csv")
    raw_orders = pd.read_csv(RAW / "orders.csv")
    cleaning_summary = pd.read_csv(ROOT / "reports" / "cleaning_validation_summary.csv")
    experiment = pd.read_csv(ROOT / "reports" / "experiment_results.csv")
    answers = pd.read_csv(ROOT / "reports" / "12_business_answers.csv")

    for frame in (delivered, refunds, cancelled):
        frame["timestamp"] = pd.to_datetime(frame["created_at_ist"], format="ISO8601", utc=False)
        frame["gmv"] = pd.to_numeric(frame["gmv"], errors="coerce")
        frame["discount"] = pd.to_numeric(frame["discount"], errors="coerce")
        frame["delivery_fee"] = pd.to_numeric(frame["delivery_fee"], errors="coerce")
        frame["promised_minutes"] = pd.to_numeric(frame["promised_minutes"], errors="coerce")
        frame["delivered_minutes"] = pd.to_numeric(frame["delivered_minutes"], errors="coerce")
        frame["hour"] = frame["timestamp"].dt.hour
        frame["period"] = frame["hour"].apply(lambda hour: "Night" if 0 <= hour < 4 else "Day")
        frame["date"] = frame["timestamp"].dt.date
        frame["week"] = ((frame["timestamp"].dt.tz_localize(None) - DATA_START.tz_localize(None)).dt.days // 7 + 1).clip(lower=1)

    delivered = delivered.merge(
        assignment[["customer_id", "experiment_group"]],
        on="customer_id",
        how="left",
    )
    refunds = refunds.merge(
        delivered[["order_id", "experiment_group"]].drop_duplicates(
            subset=["order_id"],
            keep="first",
        ),
        left_on="original_order_id",
        right_on="order_id",
        how="left",
        suffixes=("", "_delivered"),
    )

    rider_lookup = dict(
        zip(rider_cost["hour"].astype(int), rider_cost["rider_cost_per_order"].astype(float))
    )
    delivered["rider_cost"] = delivered["hour"].map(rider_lookup)

    with (RAW / "cost_sheet.json").open("r", encoding="utf-8") as handle:
        costs = json.load(handle)

    return {
        "delivered": delivered,
        "cleaned": cleaned,
        "refunds": refunds,
        "cancelled": cancelled,
        "customers": customers,
        "stores": stores,
        "assignment": assignment,
        "rider_cost": rider_cost,
        "audit": audit,
        "raw_orders": raw_orders,
        "cleaning_summary": cleaning_summary,
        "experiment": experiment,
        "answers": answers,
        "costs": costs,
    }


def apply_filters(
    frame: pd.DataFrame,
    city: list[str] | None,
    weeks: list[int],
    hour_band: str,
    experiment_group: list[str],
    assignment_column: str = "experiment_group",
    date_range: tuple[date, date] | None = None,
) -> pd.DataFrame:
    result = frame.copy()
    if city is not None:
        if len(city) == 0:
            return result.iloc[0:0]
        result = result[result["city"].isin(city)]
    if weeks:
        result = result[result["week"].isin(weeks)]
    if date_range is not None:
        start, end = date_range
        start = start.date() if hasattr(start, "date") else start
        end = end.date() if hasattr(end, "date") else end
        result = result[
            result["date"].apply(lambda value: start <= value <= end)
        ]
    if hour_band != "All":
        if hour_band in {"Night (00-before 04)", "Night (00-04)"}:
            result = result[(result["hour"] >= 0) & (result["hour"] < 4)]
        elif hour_band == "Business day (05-17)":
            result = result[result["hour"].between(5, 17)]
        else:
            result = result[result["hour"].between(18, 23)]
    if experiment_group and assignment_column in result.columns:
        result = result[result[assignment_column].isin(experiment_group)]
    return result
