from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
from datetime import date
import numpy as np
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dashboard.data_loader import apply_filters, load_data
from dashboard.components import (
    gmv_overview,
    city_hour_heatmap,
    contribution_waterfall,
    night_day_contribution_chart,
    weekly_repeat_chart,
    hourly_margin_chart,
    hourly_revenue_chart,
    night_day_chart,
    city_profitability,
    hourly_unit_economics,
    repeat_analysis,
    delivery_performance,
    refund_analysis,
    experiment_chart,
    data_quality_chart,
)
from src.config import LAUNCH_DATE, REPORTING_END_DATE
from src.economics import (
    allocated_store_night_cost,
    contribution_margins,
    eligible_night_dates_from_range,
    selected_calendar_dates,
)


def test_load_processed_data() -> None:
    data = load_data()
    assert len(data["delivered"]) > 0
    assert len(data["refunds"]) > 0
    assert set(data["delivered"]["city"]) == {"Bengaluru", "Mumbai", "Gurugram", "Hyderabad"}


def test_enterprise_styles_are_applied() -> None:
    css = (ROOT / "dashboard" / "styles.css").read_text(encoding="utf-8")
    assert "--navy: #172B27" in css
    assert "--canvas: #F3F8F5" in css
    assert "section[data-testid=\"stSidebar\"]" in css
    assert "width: 220px" in css
    assert ".main-shell" in css
    assert ".custom-sidebar" in css
    assert ".custom-nav-controls" in css
    assert "font-size: 32px" in css


def test_sidebar_navigation_changes_active_section() -> None:
    app = AppTest.from_file(str(ROOT / "dashboard" / "app.py"), default_timeout=120)
    app.run()
    assert app.exception == []
    for section in [
        "nav_Unit Economics",
        "nav_City Performance",
        "nav_Customer Analytics",
        "nav_Experiment Analysis",
        "nav_Data Quality",
        "nav_Executive Overview",
    ]:
        button = app.button(key=section)
        assert button is not None
        button.click()
        app.run()
        assert app.exception == []


def test_all_four_filters() -> None:
    data = load_data()
    delivered = data["delivered"]
    city = apply_filters(delivered, ["Mumbai"], [9], "Night (00-before 04)", ["free_delivery"])
    assert city["city"].eq("Mumbai").all()
    assert city["week"].eq(9).all()
    assert (city["hour"].ge(0) & city["hour"].lt(4)).all()
    assert city["experiment_group"].eq("free_delivery").all()


def test_each_hour_band() -> None:
    data = load_data()
    delivered = data["delivered"]
    cases = {
        "Night (00-before 04)": delivered["hour"].ge(0) & delivered["hour"].lt(4),
        "Business day (05-17)": delivered["hour"].between(5, 17),
        "Evening (18-23)": delivered["hour"].between(18, 23),
        "All": pd.Series(True, index=delivered.index),
    }
    for band, expected in cases.items():
        filtered = apply_filters(delivered, None, [], band, [])
        assert len(filtered) == int(expected.sum())


def test_each_city_and_experiment_filter() -> None:
    data = load_data()
    delivered = data["delivered"]
    for city in delivered["city"].unique():
        filtered = apply_filters(delivered, [city], [], "All", [])
        assert filtered["city"].eq(city).all()
    for group in ["free_delivery", "control"]:
        filtered = apply_filters(delivered, [], [], "All", [group])
        assert filtered["experiment_group"].eq(group).all()


def test_chart_factory_outputs() -> None:
    data = load_data()
    delivered = data["delivered"].head(5000).copy()
    refunds = data["refunds"].head(1000).copy()
    charts = [
        gmv_overview(delivered, refunds),
        night_day_chart(delivered),
        night_day_contribution_chart(-22.230519, 97.186891),
        contribution_waterfall(48.718237, 70.948757, -22.230519),
        city_profitability(delivered, data["stores"], data["costs"], 57),
        city_hour_heatmap(delivered),
        hourly_unit_economics(delivered),
        hourly_revenue_chart(delivered),
        hourly_margin_chart(delivered, dict(zip(
            data["rider_cost"]["hour"].astype(int),
            data["rider_cost"]["rider_cost_per_order"].astype(float),
        )), data["costs"]),
        repeat_analysis(delivered),
        delivery_performance(delivered),
        refund_analysis(delivered, refunds),
        experiment_chart(data["experiment"]),
        weekly_repeat_chart(delivered),
        data_quality_chart(data["cleaning_summary"]),
    ]
    assert all(chart.data for chart in charts)


def test_all_cities_and_all_dates() -> None:
    data = load_data()
    delivered = data["delivered"]
    filtered = apply_filters(
        delivered,
        None,
        [],
        "All",
        [],
        date_range=(LAUNCH_DATE, REPORTING_END_DATE),
    )
    assert len(filtered) > 0
    assert set(filtered["city"]) == {"Bengaluru", "Mumbai", "Gurugram", "Hyderabad"}


def test_single_city_selection() -> None:
    data = load_data()
    filtered = apply_filters(
        data["delivered"],
        ["Mumbai"],
        [],
        "All",
        [],
        date_range=(LAUNCH_DATE, REPORTING_END_DATE),
    )
    assert filtered["city"].eq("Mumbai").all()


def test_single_week_selection() -> None:
    data = load_data()
    filtered = apply_filters(
        data["delivered"],
        None,
        [9],
        "All",
        [],
        date_range=(LAUNCH_DATE, REPORTING_END_DATE),
    )
    assert filtered["week"].eq(9).all()
    eligible = selected_calendar_dates(
        LAUNCH_DATE,
        REPORTING_END_DATE,
        [9],
    )
    assert eligible
    assert eligible[0] >= date(2026, 9, 28)
    assert eligible[-1] <= date(2026, 10, 4)


def test_custom_date_range() -> None:
    data = load_data()
    start = date(2026, 10, 1)
    end = date(2026, 10, 10)
    filtered = apply_filters(
        data["delivered"],
        None,
        [],
        "All",
        [],
        date_range=(start, end),
    )
    assert filtered["date"].apply(lambda value: start <= value <= end).all()
    eligible = selected_calendar_dates(start, end, [])
    assert eligible == eligible_night_dates_from_range(start, end)


def test_numpy_widget_values_are_normalized() -> None:
    eligible = selected_calendar_dates(
        np.datetime64("2026-09-28"),
        np.datetime64("2026-10-04"),
        [np.int64(9)],
    )
    assert eligible


def test_zero_order_store_nights_remain_in_fixed_cost() -> None:
    data = load_data()
    eligible = selected_calendar_dates(
        date(2026, 10, 1),
        date(2026, 10, 2),
        [],
    )
    total_cost, store_count = allocated_store_night_cost(
        data["stores"],
        ["Mumbai"],
        eligible,
        2300.0,
    )
    assert store_count == 4
    assert total_cost == 4 * 2 * 2300.0


def test_day_only_selection_excludes_night_store_cost() -> None:
    data = load_data()
    frame = apply_filters(
        data["delivered"],
        None,
        [],
        "Business day (05-17)",
        [],
    )
    rider_lookup = dict(
        zip(
            data["rider_cost"]["hour"].astype(int),
            data["rider_cost"]["rider_cost_per_order"].astype(float),
        )
    )
    margins = contribution_margins(
        frame,
        rider_lookup,
        float(data["costs"]["gross_margin_on_goods"]),
        float(data["costs"]["packaging_cost_per_order"]),
        0.0,
    )
    assert margins["night"] is None
    assert margins["day"] is not None
    assert margins["blended"] == margins["day"]


def test_night_only_selection_has_allocated_store_cost() -> None:
    data = load_data()
    frame = apply_filters(
        data["delivered"],
        ["Mumbai"],
        [],
        "Night (00-before 04)",
        [],
        date_range=(LAUNCH_DATE, REPORTING_END_DATE),
    )
    rider_lookup = dict(
        zip(
            data["rider_cost"]["hour"].astype(int),
            data["rider_cost"]["rider_cost_per_order"].astype(float),
        )
    )
    eligible = selected_calendar_dates(LAUNCH_DATE, REPORTING_END_DATE, [])
    store_cost, _ = allocated_store_night_cost(
        data["stores"],
        ["Mumbai"],
        eligible,
        2300.0,
    )
    margins = contribution_margins(
        frame,
        rider_lookup,
        float(data["costs"]["gross_margin_on_goods"]),
        float(data["costs"]["packaging_cost_per_order"]),
        store_cost,
    )
    assert margins["night"] is not None
    assert margins["day"] is None
    assert abs(margins["blended"] - margins["night"]) < 1e-9


def test_blended_margin_reconciliation() -> None:
    data = load_data()
    frame = data["delivered"][
        data["delivered"]["date"].apply(
            lambda value: LAUNCH_DATE <= value <= REPORTING_END_DATE
        )
    ].copy()
    rider_lookup = dict(
        zip(
            data["rider_cost"]["hour"].astype(int),
            data["rider_cost"]["rider_cost_per_order"].astype(float),
        )
    )
    eligible = selected_calendar_dates(LAUNCH_DATE, REPORTING_END_DATE, [])
    store_cost, _ = allocated_store_night_cost(
        data["stores"],
        None,
        eligible,
        2300.0,
    )
    margins = contribution_margins(
        frame,
        rider_lookup,
        float(data["costs"]["gross_margin_on_goods"]),
        float(data["costs"]["packaging_cost_per_order"]),
        store_cost,
    )
    assert margins["night"] is not None
    assert margins["day"] is not None
    variable = (
        float(data["costs"]["gross_margin_on_goods"])
        * (frame["gmv"] - frame["discount"])
        + frame["delivery_fee"]
        - float(data["costs"]["packaging_cost_per_order"])
        - frame["hour"].map(rider_lookup)
    )
    expected_blended = (variable.sum() - store_cost) / len(frame)
    assert abs(margins["blended"] - expected_blended) < 1e-9
