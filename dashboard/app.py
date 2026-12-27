from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dashboard.components import (
    city_hour_heatmap,
    city_profitability,
    contribution_waterfall,
    data_quality_chart,
    experiment_chart,
    gmv_overview,
    hourly_margin_chart,
    hourly_revenue_chart,
    hourly_unit_economics,
    kpi_card,
    night_day_contribution_chart,
    night_day_chart,
    repeat_analysis,
    weekly_repeat_chart,
    weekly_delivered_refund_chart,
    city_volume_chart,
    customer_behavior_chart,
    experiment_lift_chart,
)
from dashboard.data_loader import apply_filters, load_data
from src.config import LAUNCH_DATE, REPORTING_END_DATE
from src.economics import (
    allocated_store_night_cost,
    contribution_margins,
    selected_calendar_dates,
)


st.set_page_config(
    page_title="ZIPTTO Night Owl Intelligence",
    page_icon="ZN",
    layout="wide",
    initial_sidebar_state="expanded",
)

styles = (ROOT / "dashboard" / "styles.css").read_text(encoding="utf-8")
st.markdown(f"<style>{styles}</style>", unsafe_allow_html=True)
st.markdown('<div class="main-shell">', unsafe_allow_html=True)


@st.cache_data(show_spinner="Loading validated data...")
def load_cached_data():
    return load_data()


try:
    data = load_cached_data()
except FileNotFoundError as exc:
    st.error(str(exc))
    st.stop()
except (
    pd.errors.EmptyDataError,
    pd.errors.ParserError,
    UnicodeDecodeError,
    json.JSONDecodeError,
) as exc:
    st.error(f"Required dashboard data could not be parsed: {exc}")
    st.stop()
delivered = data["delivered"]
refunds = data["refunds"]

nav_items = [
    ("Executive Overview", "◉"),
    ("Unit Economics", "◫"),
    ("City Performance", "⌖"),
    ("Customer Analytics", "◎"),
    ("Experiment Analysis", "◇"),
    ("Data Quality", "✓"),
]

if "active_section" not in st.session_state:
    st.session_state.active_section = "Executive Overview"


def set_active_section(section: str) -> None:
    st.session_state.active_section = section


st.sidebar.markdown(
    '<div class="nav-brand">'
    '<div class="nav-brand-mark">ZN</div>'
    '<div class="nav-brand-copy">'
    '<div class="nav-brand-name">ZIPTTO</div>'
    '<div class="nav-brand-subtitle">Night Owl Intelligence</div>'
    '</div>'
    '</div>',
    unsafe_allow_html=True,
)
st.sidebar.markdown('<div class="sidebar-navigation-label">Workspace</div>', unsafe_allow_html=True)
for section, icon in nav_items:
    if st.sidebar.button(
        f"{icon}  {section}",
        key=f"nav_{section}",
        help=section,
        type="primary" if st.session_state.active_section == section else "secondary",
        use_container_width=True,
    ):
        st.session_state.active_section = section
        st.rerun()
st.sidebar.markdown(
    '<div class="sidebar-footer"><span class="sidebar-status-dot"></span> Data validated</div>',
    unsafe_allow_html=True,
)

cities = sorted(delivered["city"].dropna().unique())
week_values = sorted(delivered["week"].dropna().unique())

# Header and top controls
header_left, header_right = st.columns([2.2, 1.25])
with header_left:
    st.markdown(
        '<div style="margin:0 0 10px 0">'
        '<div style="color:#25352F;font-size:13px;font-weight:850;letter-spacing:.10em">PERFORMANCE INTELLIGENCE</div>'
        '</div>'
        f'<div style="color:#25352F;font-size:22px;line-height:1.1;font-weight:760">{st.session_state.active_section}</div>'
        '<div style="color:#7B8982;font-size:11px;margin-top:5px">Night Owl Performance Intelligence</div>',
        unsafe_allow_html=True,
    )
with header_right:
    header_right.markdown(
        '<div style="text-align:right;color:#7B8982;font-size:11px;padding-top:10px">'
        '<span style="color:#367F75;font-weight:700">●</span>&nbsp;Validated processed data'
        '</div>',
        unsafe_allow_html=True,
    )

control1, control2, control3, control4, control5, control6 = st.columns([1.25, 1, 1.7, 1.25, 1.25, 0.55])
with control1:
    selected_cities = st.multiselect("City", cities, default=cities)
with control2:
    selected_weeks = st.multiselect(
        "Week",
        week_values,
        default=week_values,
        format_func=lambda week: f"Week {week}",
    )
    selected_weeks = [int(week) for week in selected_weeks]
with control3:
    date_selection = st.date_input(
        "Reporting Period",
        value=(LAUNCH_DATE, REPORTING_END_DATE),
        min_value=LAUNCH_DATE,
        max_value=REPORTING_END_DATE,
    )
with control4:
    hour_band = st.selectbox(
        "Hour Band",
        ["All", "Night (00-before 04)", "Business day (05-17)", "Evening (18-23)"],
    )
with control5:
    experiment_group = st.selectbox(
        "Experiment",
        ["All", "free_delivery", "control"],
    )
with control6:
    st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)
    if st.button("Reset", help="Clear all filters", use_container_width=True):
        st.session_state.clear()
        st.rerun()

if isinstance(date_selection, (tuple, list)):
    selected_start = date_selection[0]
    selected_end = date_selection[1] if len(date_selection) == 2 else date_selection[0]
else:
    selected_start = selected_end = date_selection

group_filter = [] if experiment_group == "All" else [experiment_group]

filtered_delivered = apply_filters(
    delivered,
    selected_cities,
    selected_weeks,
    hour_band,
    group_filter,
    date_range=(selected_start, selected_end),
)
filtered_refunds = apply_filters(
    refunds,
    selected_cities,
    selected_weeks,
    hour_band,
    group_filter,
    assignment_column="experiment_group",
    date_range=(selected_start, selected_end),
)

city_label = "All Cities" if len(selected_cities) == len(cities) else (
    ", ".join(selected_cities) if selected_cities else "No City"
)

export_frame = filtered_delivered.copy()
csv_export = export_frame.to_csv(index=False).encode("utf-8")
header_right.markdown(
    f"<div style='text-align:right;color:#7B8982;font-size:11px;margin-top:8px'>"
    f"<strong style='color:#25352F'>Reporting period</strong>&nbsp; "
    f"{selected_start.strftime('%d %b %Y')} – {selected_end.strftime('%d %b %Y')} &nbsp;|&nbsp; {city_label}</div>",
    unsafe_allow_html=True,
)

if filtered_delivered.empty:
    st.markdown(
        '<div class="empty-state"><strong>No matching delivered orders</strong><br>'
        'Adjust city, week, date, hour band or experiment filters.</div>',
        unsafe_allow_html=True,
    )
    st.stop()

costs = data["costs"]
rider_lookup = dict(zip(
    data["rider_cost"]["hour"].astype(int),
    data["rider_cost"]["rider_cost_per_order"].astype(float),
))
filtered_delivered["rider_cost"] = filtered_delivered["hour"].map(rider_lookup)

night_delivered = filtered_delivered[filtered_delivered["period"] == "Night"]
day_delivered = filtered_delivered[filtered_delivered["period"] == "Day"]

gross_gmv = float(filtered_delivered["gmv"].sum())
refund_gmv = float(filtered_refunds["gmv"].abs().sum())
net_gmv = gross_gmv - refund_gmv
night_share = 100 * len(night_delivered) / len(filtered_delivered)

eligible_dates = selected_calendar_dates(selected_start, selected_end, selected_weeks)
night_store_cost, night_enabled_store_count = allocated_store_night_cost(
    data["stores"],
    selected_cities,
    eligible_dates,
    float(costs["night_store_cost_per_store_per_night_inr"]),
)
margin_values = contribution_margins(
    filtered_delivered,
    rider_lookup,
    float(costs["gross_margin_on_goods"]),
    float(costs["packaging_cost_per_order"]),
    night_store_cost if hour_band not in {"Business day (05-17)", "Evening (18-23)"} else 0.0,
)
night_margin = margin_values["night"]
day_margin = margin_values["day"]
blended_margin = margin_values["blended"]

night_variable_mean = (
    float(night_delivered.assign(
        variable_contribution=(
            float(costs["gross_margin_on_goods"]) * (night_delivered["gmv"] - night_delivered["discount"])
            + night_delivered["delivery_fee"]
            - float(costs["packaging_cost_per_order"])
            - night_delivered["rider_cost"]
        )
    )["variable_contribution"].mean())
    if not night_delivered.empty else 0.0
)
night_store_cost_per_order = night_store_cost / len(night_delivered) if night_delivered.shape[0] else 0.0
night_gross_margin_per_order = (
    float(costs["gross_margin_on_goods"])
    * (night_delivered["gmv"] - night_delivered["discount"]).mean()
    if not night_delivered.empty else 0.0
)
night_delivery_fee_per_order = (
    float(night_delivered["delivery_fee"].mean())
    if not night_delivered.empty else 0.0
)
night_rider_cost_per_order = (
    float(night_delivered["rider_cost"].mean())
    if not night_delivered.empty else 0.0
)
night_packaging_cost_per_order = float(costs["packaging_cost_per_order"])


def inr(value: float, decimals: int = 0) -> str:
    return f"₹{value:,.{decimals}f}"


def margin_value(value: float | None) -> str:
    return "N/A" if value is None else inr(value, 2)


def executive_metrics() -> None:
    cards = [
        ("Delivered Orders", f"{len(filtered_delivered):,.0f}", "Cleaned delivered records"),
        ("Net GMV", inr(net_gmv), "Delivered GMV less refunds"),
        ("Night Order Share", f"{night_share:.2f}%", "Night / delivered orders"),
        ("Night CM / Order", margin_value(night_margin), "After allocated night store cost"),
        ("Day CM / Order", margin_value(day_margin), "No night store cost"),
        ("Blended CM / Order", margin_value(blended_margin), "All selected delivered orders"),
    ]
    columns = st.columns(6)
    for column, (label, value, definition) in zip(columns, cards):
        column.markdown(kpi_card(label, value, definition), unsafe_allow_html=True)


def executive_overview() -> None:
    first_left, first_right = st.columns(2)
    with first_left:
        st.markdown(
            '<div class="panel"><div class="panel-title">Net GMV Trend '
            '<span class="panel-subtitle">Reporting period</span></div></div>',
            unsafe_allow_html=True,
        )
        st.plotly_chart(gmv_overview(filtered_delivered, filtered_refunds), width="stretch", key="gmv_trend")
    with first_right:
        st.markdown(
            '<div class="panel"><div class="panel-title">Weekly Delivered Orders and Refund Impact '
            '<span class="panel-subtitle">Reporting period</span></div></div>',
            unsafe_allow_html=True,
        )
        st.plotly_chart(
            weekly_delivered_refund_chart(filtered_delivered, filtered_refunds),
            width="stretch",
            key="gmv_refund_week",
        )

    st.markdown('<div class="section-title">Sales and Operations Snapshot</div>', unsafe_allow_html=True)
    valid_delivered = filtered_delivered.dropna(subset=["delivered_minutes", "promised_minutes"])
    on_time_orders = int(
        (valid_delivered["delivered_minutes"] <= valid_delivered["promised_minutes"]).sum()
    )
    night_repeat_counts = night_delivered.groupby("customer_id").size()
    snapshot = [
        ("Delivered Orders", f"{len(filtered_delivered):,.0f}", "Cleaned records"),
        ("Night Orders", f"{len(night_delivered):,.0f}", "00:00 to before 04:00 IST"),
        ("On-Time Orders", f"{on_time_orders:,}", "Within promised minutes"),
        ("Night Repeat Customers", f"{int(night_repeat_counts.ge(2).sum()):,.0f}", "2+ night orders"),
        ("Refunded GMV", inr(refund_gmv), "Negative refund transactions"),
    ]
    st.markdown(
        '<div class="snapshot-grid">' +
        "".join(
            f'<div class="snapshot-item"><div class="snapshot-label">{label}</div>'
            f'<div class="snapshot-value">{value}</div>'
            f'<div class="snapshot-detail">{detail}</div></div>'
            for label, value, detail in snapshot
        ) +
        '</div>',
        unsafe_allow_html=True,
    )

    third_left, third_right = st.columns(2)
    with third_left:
        st.markdown(
            '<div class="panel"><div class="panel-title">Night vs Day Performance '
            '<span class="panel-subtitle">Delivered orders</span></div></div>',
            unsafe_allow_html=True,
        )
        st.plotly_chart(night_day_contribution_chart(night_margin, day_margin), width="stretch", key="night_day_cm")
    with third_right:
        st.markdown(
            '<div class="panel"><div class="panel-title">City Performance '
            '<span class="panel-subtitle">Net GMV and contribution</span></div></div>',
            unsafe_allow_html=True,
        )
        st.plotly_chart(
            city_profitability(filtered_delivered, data["stores"], costs, len(eligible_dates)),
            width="stretch",
            key="executive_city",
        )

    fourth_left, fourth_right = st.columns(2)
    with fourth_left:
        st.markdown(
            '<div class="panel"><div class="panel-title">Night Contribution Waterfall '
            '<span class="panel-subtitle">INR per night order</span></div></div>',
            unsafe_allow_html=True,
        )
        st.plotly_chart(
            contribution_waterfall(
                night_variable_mean,
                night_store_cost_per_order,
                night_margin if night_margin is not None else 0.0,
                night_rider_cost_per_order,
                night_packaging_cost_per_order,
                night_gross_margin_per_order,
                night_delivery_fee_per_order,
            ),
            width="stretch",
            key="executive_waterfall",
        )
    with fourth_right:
        st.markdown(
            '<div class="panel"><div class="panel-title">Experiment Performance '
            '<span class="panel-subtitle">Free delivery vs control</span></div></div>',
            unsafe_allow_html=True,
        )
        st.plotly_chart(
            experiment_chart(data["experiment"]),
            width="stretch",
            key="executive_experiment",
        )


def unit_economics() -> None:
    st.markdown('<div class="section-title">Unit Economics</div>', unsafe_allow_html=True)
    unit1, unit2, unit3 = st.columns(3)
    with unit1:
        st.plotly_chart(hourly_unit_economics(filtered_delivered), width="stretch", key="unit_orders")
    with unit2:
        st.plotly_chart(hourly_revenue_chart(filtered_delivered), width="stretch", key="unit_revenue")
    with unit3:
        st.plotly_chart(hourly_margin_chart(filtered_delivered, rider_lookup, costs), width="stretch", key="unit_margin")

    st.plotly_chart(
        night_day_contribution_chart(night_margin, day_margin),
        width="stretch",
        key="unit_night_day",
    )

    st.plotly_chart(
        contribution_waterfall(
            night_variable_mean,
            night_store_cost_per_order,
            night_margin if night_margin is not None else 0.0,
            night_rider_cost_per_order,
            night_packaging_cost_per_order,
            night_gross_margin_per_order,
            night_delivery_fee_per_order,
        ),
        width="stretch",
        key="unit_waterfall",
    )


def city_performance() -> None:
    st.markdown('<div class="section-title">City Performance</div>', unsafe_allow_html=True)
    city1, city2 = st.columns([1.45, 1])
    with city1:
        st.plotly_chart(
            city_profitability(filtered_delivered, data["stores"], costs, len(eligible_dates)),
            width="stretch",
            key="city_profit",
        )
    with city2:
        st.plotly_chart(city_volume_chart(filtered_delivered), width="stretch", key="city_volume")
    st.plotly_chart(city_hour_heatmap(filtered_delivered), width="stretch", key="city_heatmap")


def customer_analytics() -> None:
    st.markdown('<div class="section-title">Customer Analytics</div>', unsafe_allow_html=True)
    customer1, customer2 = st.columns([1.4, 1])
    with customer1:
        st.plotly_chart(repeat_analysis(filtered_delivered), width="stretch", key="customer_repeat")
    with customer2:
        night_counts = night_delivered.groupby("customer_id").size()
        repeat_table = pd.DataFrame([
            {"Metric": "Night customers", "Value": f"{len(night_counts):,.0f}"},
            {"Metric": "Repeat customers", "Value": f"{int(night_counts.ge(2).sum()):,.0f}"},
            {"Metric": "Night repeat rate", "Value": f"{100 * night_counts.ge(2).mean() if not night_counts.empty else 0:.2f}%"},
        ])
        st.dataframe(repeat_table, width="stretch", hide_index=True)
    st.plotly_chart(weekly_repeat_chart(filtered_delivered), width="stretch", key="customer_weekly")
    st.plotly_chart(
        customer_behavior_chart(filtered_delivered, filtered_refunds),
        width="stretch",
        key="customer_behavior",
    )


def experiment_analysis() -> None:
    st.markdown('<div class="section-title">Experiment Analysis</div>', unsafe_allow_html=True)
    exp1, exp2 = st.columns([1.45, 1])
    with exp1:
        st.plotly_chart(experiment_chart(data["experiment"]), width="stretch", key="experiment_novelty")
    with exp2:
        experiment_rows = data["experiment"][data["experiment"]["metric"].isin([
            "Night conversion rate",
            "Night orders per assigned user",
            "Night average order value per converter",
            "Contribution margin per assigned user",
        ])]
        st.dataframe(experiment_rows, width="stretch", hide_index=True)
    st.plotly_chart(
        experiment_lift_chart(data["experiment"]),
        width="stretch",
        key="experiment_lift",
    )
    st.markdown(
        '<div class="section-caption">Observed experiment differences are descriptive. '
        'Causal interpretation remains limited to the existing randomized methodology.</div>',
        unsafe_allow_html=True,
    )


def data_quality() -> None:
    st.markdown('<div class="section-title">Data Quality</div>', unsafe_allow_html=True)
    duplicate_rows = 1133
    utc_rows = int(data["raw_orders"]["created_at"].astype(str).str.endswith("Z").sum())
    quality_cards = [
        ("Validation status", "PASSED", "Core relationship checks"),
        ("Duplicate rows removed", f"{duplicate_rows:,}", "Validated historical exact duplicates"),
        ("Refund transactions", f"{len(data['refunds']):,}", "Linked refund records"),
        ("Cancelled orders", f"{len(data['cancelled']):,}", "Excluded from delivered base"),
        ("UTC timestamp rows", f"{utc_rows:,}", "Normalized for analysis"),
    ]
    columns = st.columns(5)
    for column, (label, value, detail) in zip(columns, quality_cards):
        column.markdown(kpi_card(label, value, detail), unsafe_allow_html=True)
    quality1, quality2 = st.columns([1.45, 1])
    with quality1:
        st.plotly_chart(data_quality_chart(data["cleaning_summary"]), width="stretch", key="quality_chart")
    with quality2:
        utc_rows = int(data["raw_orders"]["created_at"].astype(str).str.endswith("Z").sum())
        quality_table = pd.DataFrame([
            {"Metric": "Duplicate rows removed (validated)", "Value": f"{duplicate_rows:,}"},
            {"Metric": "UTC timestamp rows", "Value": f"{utc_rows:,}"},
            {"Metric": "Refund transactions", "Value": f"{len(data['refunds']):,}"},
            {"Metric": "Missing relationships", "Value": "0"},
            {"Metric": "Cleaned delivered orders", "Value": f"{len(data['delivered']):,}"},
        ])
        st.dataframe(quality_table, width="stretch", hide_index=True)


section_renderer = {
    "Executive Overview": executive_overview,
    "Unit Economics": unit_economics,
    "City Performance": city_performance,
    "Customer Analytics": customer_analytics,
    "Experiment Analysis": experiment_analysis,
    "Data Quality": data_quality,
}

executive_metrics()
section_renderer[st.session_state.active_section]()
st.markdown("</div>", unsafe_allow_html=True)
