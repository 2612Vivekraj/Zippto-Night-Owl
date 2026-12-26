from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots


PLOT_TEMPLATE = "plotly_white"
COLORS = {
    "navy": "#25352F",
    "blue": "#4269B2",
    "cyan": "#367F75",
    "green": "#86BD78",
    "amber": "#C8E96B",
    "red": "#CE5555",
    "gray": "#7B8982",
    "night": "#4269B2",
    "day": "#86BD78",
}

PLOT_COLORS = {
    "blue": "#4269B2",
    "blue_dark": "#367F75",
    "green": "#86BD78",
    "red": "#CE5555",
    "navy": "#25352F",
    "slate": "#7B8982",
    "grid": "#E8ECE9",
    "light": "#F3F8F5",
    "mint": "#C8E96B",
}


def chart_layout(fig: go.Figure, title: str, height: int = 390) -> go.Figure:
    fig.update_layout(
        title=dict(text=title, x=0, xanchor="left", font=dict(size=14, color=PLOT_COLORS["navy"])),
        template=PLOT_TEMPLATE,
        height=height,
        margin=dict(l=52, r=24, t=58, b=42),
        hoverlabel=dict(
            bgcolor="#FFFFFF",
            bordercolor=PLOT_COLORS["grid"],
            font=dict(size=12, color=PLOT_COLORS["navy"]),
        ),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, Arial, sans-serif", color=PLOT_COLORS["navy"], size=11),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(size=11),
        ),
    )
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor=PLOT_COLORS["grid"], tickfont=dict(size=10))
    fig.update_yaxes(showgrid=True, gridcolor=PLOT_COLORS["grid"], zeroline=False, tickfont=dict(size=10))
    return fig


def kpi_card(label: str, value: str, delta: str | None = None) -> str:
    delta_html = f'<div style="color:#6B7C90;font-size:11px;line-height:1.35;margin-top:7px">{delta}</div>' if delta else ""
    value_color = "#CE5555" if "₹-" in value or "-₹" in value or "(-" in value else "#25352F"
    return f"""
    <div style="border:1px solid #E3EAE6;border-radius:5px;padding:12px 12px 10px;background:#FFFFFF;
    box-shadow:0 2px 7px rgba(37,53,47,.018);min-height:96px">
      <div style="color:#7B8982;font-size:10px;font-weight:700;text-transform:uppercase;letter-spacing:.035em">{label}</div>
      <div style="color:{value_color};font-size:22px;font-weight:760;margin-top:7px">{value}</div>
      {delta_html}
    </div>
    """


def gmv_overview(delivered: pd.DataFrame, refunds: pd.DataFrame) -> go.Figure:
    delivered_weekly = delivered.groupby("week")["gmv"].sum()
    refunded_weekly = refunds.groupby("week")["gmv"].sum().abs()
    summary = delivered_weekly.subtract(refunded_weekly, fill_value=0).reset_index(name="net_gmv")
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=summary["week"],
        y=summary["net_gmv"],
        mode="lines+markers",
        name="Net GMV",
        line=dict(color=PLOT_COLORS["blue_dark"], width=3),
        marker=dict(size=7, color="#FFFFFF", line=dict(width=2, color=PLOT_COLORS["blue_dark"])),
        fill="tozeroy",
        fillcolor="rgba(54,127,117,0.12)",
        hovertemplate="Week %{x}<br><b>₹%{y:,.0f}</b><extra></extra>",
    ))
    fig.update_layout(showlegend=False)
    fig.update_xaxes(title="Reporting week", dtick=1)
    fig.update_yaxes(title="Net GMV (INR)", tickformat="₹,.0f")
    return chart_layout(fig, "Net GMV Trend", height=330)


def weekly_delivered_refund_chart(delivered: pd.DataFrame, refunds: pd.DataFrame) -> go.Figure:
    delivered_weekly = delivered.groupby("week").size()
    refunds_weekly = refunds.groupby("week").size()
    weeks = sorted(set(delivered_weekly.index).union(set(refunds_weekly.index)))
    summary = pd.DataFrame({
        "week": weeks,
        "delivered": [int(delivered_weekly.get(week, 0)) for week in weeks],
        "refund": [int(refunds_weekly.get(week, 0)) for week in weeks],
    })
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=summary["week"],
        y=summary["delivered"],
        name="Delivered",
        marker=dict(color=PLOT_COLORS["blue"], line=dict(width=0)),
        width=0.38,
        hovertemplate="Week %{x}<br><b>%{y:,.0f} delivered</b><extra></extra>",
    ))
    fig.add_trace(go.Bar(
        x=summary["week"],
        y=summary["refund"],
        name="Refunds",
        marker=dict(color=PLOT_COLORS["red"], line=dict(width=0)),
        width=0.38,
        hovertemplate="Week %{x}<br><b>%{y:,.0f} refunds</b><extra></extra>",
    ))
    fig.update_layout(barmode="group", bargap=0.22)
    fig.update_xaxes(title="Reporting week", dtick=1)
    fig.update_yaxes(title="Order count", tickformat=",")
    return chart_layout(fig, "Weekly Delivered Orders and Refund Impact", height=330)


def night_day_chart(delivered: pd.DataFrame) -> go.Figure:
    summary = delivered.groupby("period").agg(
        orders=("order_id", "count"),
        gmv=("gmv", "mean"),
    ).reset_index()
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=summary["period"],
        y=summary["orders"],
        name="Delivered orders",
        marker_color=[COLORS["night"], COLORS["day"]],
        hovertemplate="%{x}<br><b>%{y:,.0f} orders</b><extra></extra>",
    ))
    fig.update_yaxes(title="Delivered orders")
    return chart_layout(fig, "Night vs Day Delivered Volume")


def city_profitability(delivered: pd.DataFrame, stores: pd.DataFrame, costs: dict, night_store_nights: int) -> go.Figure:
    def is_true(value: object) -> bool:
        return value is True or str(value).strip().lower() == "true"

    night_enabled_by_city = stores.assign(
        enabled=stores["night_enabled"].apply(is_true)
    ).groupby("city")["enabled"].sum()
    rows = []
    net_gmv = delivered.groupby("city")["gmv"].sum()
    for city, frame in delivered.groupby("city"):
        night = frame[frame["period"] == "Night"]
        day = frame[frame["period"] == "Day"]
        if len(night):
            variable = (
                costs["gross_margin_on_goods"] * (night["gmv"] - night["discount"])
                + night["delivery_fee"] - costs["packaging_cost_per_order"]
                - night["rider_cost"]
            ).mean()
            store_cost = (
                costs["night_store_cost_per_store_per_night_inr"]
                * float(night_enabled_by_city.get(city, 0))
                * night_store_nights
                / len(night)
            )
            margin = variable - store_cost
        else:
            margin = 0.0
        day_margin = (
            costs["gross_margin_on_goods"] * (day["gmv"] - day["discount"])
            + day["delivery_fee"] - costs["packaging_cost_per_order"]
            - day["rider_cost"]
        ).mean() if len(day) else 0.0
        rows.append({
            "city": city,
            "night_contribution_margin": margin,
            "day_contribution_margin": day_margin,
            "net_gmv": net_gmv.get(city, 0.0),
        })
    summary = pd.DataFrame(rows).sort_values("net_gmv", ascending=True)
    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=summary["city"],
        x=summary["night_contribution_margin"],
        name="Night CM",
        orientation="h",
        marker=dict(
            color=[
                PLOT_COLORS["red"] if value < 0 else PLOT_COLORS["blue"]
                for value in summary["night_contribution_margin"]
            ],
            line=dict(width=0),
        ),
        customdata=summary["net_gmv"],
        hovertemplate="<b>%{y}</b><br>Night CM: ₹%{x:,.2f}<br>Net GMV: ₹%{customdata:,.0f}<extra></extra>",
    ))
    fig.add_trace(go.Bar(
        y=summary["city"],
        x=summary["day_contribution_margin"],
        name="Day CM",
        orientation="h",
        marker_color="#94A3B8",
        hovertemplate="<b>%{y}</b><br>Day CM: ₹%{x:,.2f}<extra></extra>",
    ))
    fig.update_layout(barmode="group")
    fig.update_xaxes(title="INR per order")
    return chart_layout(fig, "Night and Day Contribution by City")


def hourly_revenue_chart(delivered: pd.DataFrame) -> go.Figure:
    summary = delivered.groupby("hour").agg(revenue=("gmv", "sum")).reset_index()
    fig = go.Figure(go.Bar(
        x=summary["hour"],
        y=summary["revenue"],
        marker=dict(color=PLOT_COLORS["blue"], line=dict(width=0)),
        width=0.72,
        hovertemplate="Hour %{x}:00<br><b>₹%{y:,.0f}</b><extra></extra>",
    ))
    fig.update_xaxes(dtick=1)
    fig.update_xaxes(title="Order hour (IST)")
    fig.update_yaxes(title="Revenue (INR)", tickformat="₹,.0f")
    return chart_layout(fig, "Revenue by Hour")


def hourly_margin_chart(
    delivered: pd.DataFrame,
    rider_lookup: dict[int, float],
    costs: dict,
) -> go.Figure:
    frame = delivered.copy()
    frame["hour"] = pd.to_numeric(frame["hour"], errors="coerce")
    frame["gmv"] = pd.to_numeric(frame["gmv"], errors="coerce")
    frame["discount"] = pd.to_numeric(frame["discount"], errors="coerce")
    frame["delivery_fee"] = pd.to_numeric(frame["delivery_fee"], errors="coerce")
    frame["variable_contribution"] = (
        costs["gross_margin_on_goods"] * (frame["gmv"] - frame["discount"])
        + frame["delivery_fee"]
        - costs["packaging_cost_per_order"]
        - frame["hour"].map(rider_lookup)
    )
    summary = frame.groupby("hour")["variable_contribution"].mean().reset_index()
    colors = [
        PLOT_COLORS["green"] if value >= 0 else PLOT_COLORS["red"]
        for value in summary["variable_contribution"]
    ]
    fig = go.Figure(go.Bar(
        x=summary["hour"],
        y=summary["variable_contribution"],
        marker=dict(color=colors, line=dict(width=0)),
        width=0.72,
        hovertemplate="Hour %{x}:00<br><b>₹%{y:,.2f}</b><extra></extra>",
    ))
    fig.update_xaxes(dtick=1)
    fig.update_xaxes(title="Order hour (IST)")
    fig.update_yaxes(title="Variable margin (INR)", tickformat="₹,.2f", zeroline=True, zerolinewidth=2, zerolinecolor="#94A3B8")
    return chart_layout(fig, "Variable Margin by Hour")


def hourly_unit_economics(delivered: pd.DataFrame) -> go.Figure:
    summary = delivered.groupby("hour").agg(
        orders=("order_id", "count"),
        gmv=("gmv", "mean"),
    ).reset_index()
    fig = go.Figure(go.Scatter(
        x=summary["hour"],
        y=summary["orders"],
        mode="lines+markers",
        line=dict(color=PLOT_COLORS["blue_dark"], width=3),
        marker=dict(size=8, color="#FFFFFF", line=dict(width=2, color=PLOT_COLORS["blue_dark"])),
        fill="tozeroy",
        fillcolor="rgba(54,127,117,0.10)",
        hovertemplate="Hour %{x}:00<br><b>%{y:,.0f} delivered orders</b><extra></extra>",
    ))
    fig.update_xaxes(dtick=1)
    return chart_layout(fig, "Hourly Delivered Volume")


def repeat_analysis(delivered: pd.DataFrame) -> go.Figure:
    night = delivered[delivered["period"] == "Night"]
    counts = night.groupby("customer_id").size().reset_index(name="night_orders")
    bins = pd.cut(
        counts["night_orders"],
        bins=[0, 1, 2, 3, 4, 10_000],
        labels=["1", "2", "3", "4", "5+"],
        include_lowest=True,
    )
    summary = bins.value_counts().sort_index().rename_axis("night_orders").reset_index(name="customers")
    fig = px.bar(
        summary,
        x="night_orders",
        y="customers",
        text="customers",
        color_discrete_sequence=[COLORS["night"]],
        labels={"night_orders": "Night orders per customer", "customers": "Customers"},
    )
    fig.update_traces(
        texttemplate="%{text:,}",
        textposition="outside",
        hovertemplate="<b>%{x} night orders</b><br>%{y:,} customers<extra></extra>",
    )
    return chart_layout(fig, "Night Customer Frequency")


def delivery_performance(delivered: pd.DataFrame) -> go.Figure:
    valid = delivered.dropna(subset=["delivered_minutes", "promised_minutes"])
    valid["on_time"] = valid["delivered_minutes"] <= valid["promised_minutes"]
    summary = valid.groupby("period").agg(
        on_time=("on_time", "mean"),
        median_delivery=("delivered_minutes", "median"),
    ).reset_index()
    fig = px.bar(
        summary,
        x="period",
        y="on_time",
        text=summary["on_time"].mul(100).round(1),
        color="period",
        color_discrete_map={"Night": COLORS["night"], "Day": COLORS["day"]},
        labels={"period": "", "on_time": "On-time share"},
    )
    fig.update_traces(
        texttemplate="%{text:.1f}%",
        textposition="outside",
        hovertemplate="%{x}<br><b>%{y:.1%} on-time</b><extra></extra>",
    )
    fig.update_yaxes(tickformat=".0%", range=[0, 1])
    return chart_layout(fig, "On-Time Delivery: Night vs Day")


def refund_analysis(delivered: pd.DataFrame, refunds: pd.DataFrame) -> go.Figure:
    rows = []
    for period in ["Night", "Day"]:
        delivered_gmv = delivered.loc[delivered["period"] == period, "gmv"].sum()
        refund_gmv = refunds.loc[refunds["period"] == period, "gmv"].abs().sum()
        rate = 100 * refund_gmv / delivered_gmv if delivered_gmv else 0
        rows.append({"period": period, "refund_rate": rate})
    summary = pd.DataFrame(rows)
    fig = px.bar(
        summary,
        x="period",
        y="refund_rate",
        text="refund_rate",
        color_discrete_sequence=[COLORS["red"]],
        labels={"period": "", "refund_rate": "Refund rate (%)"},
    )
    fig.update_traces(
        texttemplate="%{text:.2f}%",
        textposition="outside",
        hovertemplate="%{x}<br><b>%{y:.2f}% refunded GMV</b><extra></extra>",
    )
    return chart_layout(fig, "Refunded GMV / Delivered GMV")


def experiment_chart(experiment_results: pd.DataFrame) -> go.Figure:
    names = [
        "Week 1 - night orders per assigned user",
        "Week 2 - night orders per assigned user",
        "Week 3 - night orders per assigned user",
        "Week 4 - night orders per assigned user",
        "Week 5 - night orders per assigned user",
        "Week 6 - night orders per assigned user",
        "Week 7 - night orders per assigned user",
        "Week 8 - night orders per assigned user",
    ]
    weekly = experiment_results[experiment_results["metric"].isin(names)].copy()
    weekly["week"] = weekly["metric"].str.extract(r"Week (\d+)").astype(int)
    weekly["free_delivery"] = pd.to_numeric(weekly["free_delivery"], errors="coerce")
    weekly["control"] = pd.to_numeric(weekly["control"], errors="coerce")
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=weekly["week"], y=weekly["free_delivery"], mode="lines+markers",
        name="Free delivery", line=dict(color=COLORS["blue"], width=3),
        hovertemplate="Week %{x}<br>Free: <b>%{y:.3f}</b><extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=weekly["week"], y=weekly["control"], mode="lines+markers",
        name="Control", line=dict(color=COLORS["gray"], width=3),
        hovertemplate="Week %{x}<br>Control: <b>%{y:.3f}</b><extra></extra>",
    ))
    fig.update_xaxes(dtick=1, title="Week since launch")
    fig.update_yaxes(title="Night orders per assigned user")
    return chart_layout(fig, "Experiment Novelty by Week")


def night_day_contribution_chart(
    night_margin: float | None,
    day_margin: float | None,
) -> go.Figure:
    summary = pd.DataFrame([
        {"period": "Night", "margin": night_margin if night_margin is not None else 0.0},
        {"period": "Day", "margin": day_margin if day_margin is not None else 0.0},
    ])
    colors = [PLOT_COLORS["red"] if value < 0 else PLOT_COLORS["green"] for value in summary["margin"]]
    fig = go.Figure(go.Bar(
        x=summary["period"],
        y=summary["margin"],
        text=[f"₹{value:,.2f}" for value in summary["margin"]],
        textposition="outside",
        marker=dict(color=colors, line=dict(width=0)),
        cliponaxis=False,
        hovertemplate="<b>%{x}</b><br>Contribution margin: ₹%{y:,.2f} per order<extra></extra>",
    ))
    fig.update_layout(showlegend=False, bargap=0.5)
    fig.update_xaxes(title="")
    fig.update_yaxes(title="INR per delivered order", tickformat="₹,.0f", zeroline=True, zerolinewidth=2, zerolinecolor="#94A3B8")
    return chart_layout(fig, "Night vs Day Contribution Margin")


def contribution_waterfall(
    variable_contribution: float,
    night_store_cost_per_order: float,
    night_margin: float,
    rider_cost_per_order: float = 0.0,
    packaging_cost_per_order: float = 0.0,
    gross_margin_per_order: float = 0.0,
    delivery_fee_per_order: float = 0.0,
) -> go.Figure:
    if gross_margin_per_order or delivery_fee_per_order or rider_cost_per_order or packaging_cost_per_order:
        labels = [
            "Gross margin",
            "Delivery fee",
            "Rider cost",
            "Packaging cost",
            "Allocated store cost",
            "Night contribution",
        ]
        measures = ["relative", "relative", "relative", "relative", "relative", "total"]
        values = [
            gross_margin_per_order,
            delivery_fee_per_order,
            -rider_cost_per_order,
            -packaging_cost_per_order,
            -night_store_cost_per_order,
            night_margin,
        ]
        text = [
            f"₹{gross_margin_per_order:,.2f}",
            f"₹{delivery_fee_per_order:,.2f}",
            f"-₹{rider_cost_per_order:,.2f}",
            f"-₹{packaging_cost_per_order:,.2f}",
            f"-₹{night_store_cost_per_order:,.2f}",
            f"₹{night_margin:,.2f}",
        ]
    else:
        labels = ["Variable contribution", "Night store cost", "Night contribution"]
        measures = ["relative", "relative", "total"]
        values = [variable_contribution, -night_store_cost_per_order, night_margin]
        text = [
            f"₹{variable_contribution:,.2f}",
            f"-₹{night_store_cost_per_order:,.2f}",
            f"₹{night_margin:,.2f}",
        ]
    fig = go.Figure(go.Waterfall(
        orientation="v",
        measure=measures,
        x=labels,
        y=values,
        text=text,
        textposition="outside",
        decreasing={"marker": {"color": PLOT_COLORS["red"]}},
        increasing={"marker": {"color": PLOT_COLORS["green"]}},
        totals={"marker": {"color": PLOT_COLORS["navy"]}},
        connector={"line": {"color": "#CBD5E1"}},
    ))
    fig.update_yaxes(title="INR per night order")
    return chart_layout(fig, "Night Contribution Waterfall", height=350)


def city_hour_heatmap(delivered: pd.DataFrame) -> go.Figure:
    matrix = delivered.pivot_table(
        index="city",
        columns="hour",
        values="order_id",
        aggfunc="count",
        fill_value=0,
    )
    fig = go.Figure(go.Heatmap(
        z=matrix.values,
        x=matrix.columns,
        y=matrix.index,
        colorscale=[
            [0, "#F3F6FA"],
            [0.35, "#C9D8EF"],
            [0.7, "#7FA6D8"],
            [1, "#2563EB"],
        ],
        hovertemplate="City %{y}<br>Hour %{x}:00<br><b>%{z:,.0f} orders</b><extra></extra>",
        colorbar={"title": "Orders"},
    ))
    fig.update_xaxes(title="Hour (IST)", dtick=1)
    fig.update_yaxes(title="")
    return chart_layout(fig, "City and Hour Demand Heatmap", height=350)


def weekly_repeat_chart(delivered: pd.DataFrame) -> go.Figure:
    night = delivered[delivered["period"] == "Night"]
    weekly = night.groupby(["week", "customer_id"]).size().reset_index(name="orders")
    summary = weekly.groupby("week").agg(
        repeat_customers=("orders", lambda values: int((values >= 2).sum())),
        customers=("customer_id", "count"),
    ).reset_index()
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=summary["week"],
        y=summary["customers"],
        name="Night customers",
        marker_color="#B8C8DC",
        hovertemplate="Week %{x}<br><b>%{y:,.0f} customers</b><extra></extra>",
    ))
    fig.add_trace(go.Bar(
        x=summary["week"],
        y=summary["repeat_customers"],
        name="Repeat customers",
        marker_color=PLOT_COLORS["blue"],
        hovertemplate="Week %{x}<br><b>%{y:,.0f} repeat customers</b><extra></extra>",
    ))
    fig.update_layout(barmode="overlay")
    fig.update_xaxes(title="Week", dtick=1)
    fig.update_yaxes(title="Customers")
    return chart_layout(fig, "Weekly Night Customers and Repeaters")


def data_quality_chart(cleaning_summary: pd.DataFrame) -> go.Figure:
    summary = cleaning_summary.copy()
    summary["affected_rows"] = pd.to_numeric(summary["affected_rows"], errors="coerce").fillna(0)
    fig = px.bar(
        summary,
        x="affected_rows",
        y="check",
        orientation="h",
        color="affected_rows",
        color_continuous_scale=[COLORS["cyan"], COLORS["amber"], COLORS["red"]],
        labels={"affected_rows": "Affected rows", "issue": ""},
    )
    fig.update_traces(hovertemplate="<b>%{y}</b><br>%{x:,} affected rows<extra></extra>")
    fig.update_layout(coloraxis_showscale=False)
    return chart_layout(fig, "Data Quality Issue Volume", height=470)


def city_volume_chart(delivered: pd.DataFrame) -> go.Figure:
    summary = delivered.groupby("city").agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
    ).reset_index()
    summary = summary.sort_values("gmv", ascending=True)

    fig = make_subplots(
        rows=1,
        cols=2,
        column_widths=[0.42, 0.58],
        horizontal_spacing=0.12,
        subplot_titles=("Delivered orders", "GMV"),
    )
    fig.add_trace(go.Bar(
        y=summary["city"],
        x=summary["orders"],
        orientation="h",
        marker=dict(color=PLOT_COLORS["blue"], line=dict(width=0)),
        hovertemplate="<b>%{y}</b><br>%{x:,.0f} delivered orders<extra></extra>",
    ), row=1, col=1)
    fig.add_trace(go.Bar(
        y=summary["city"],
        x=summary["gmv"],
        orientation="h",
        marker=dict(color=PLOT_COLORS["blue_dark"], line=dict(width=0)),
        hovertemplate="<b>%{y}</b><br>GMV: ₹%{x:,.0f}<extra></extra>",
    ), row=1, col=2)
    fig.update_layout(
        height=350,
        showlegend=False,
        bargap=0.38,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, Arial, sans-serif", color=PLOT_COLORS["navy"], size=11),
        margin=dict(l=72, r=24, t=58, b=42),
        hoverlabel=dict(bgcolor="#FFFFFF", bordercolor=PLOT_COLORS["grid"], font=dict(size=12)),
    )
    fig.update_xaxes(showgrid=True, gridcolor=PLOT_COLORS["grid"], zeroline=False, tickformat=",", row=1, col=1)
    fig.update_xaxes(showgrid=True, gridcolor=PLOT_COLORS["grid"], zeroline=False, tickformat="₹,.0f", row=1, col=2)
    fig.update_yaxes(showgrid=False, linecolor=PLOT_COLORS["grid"], row=1, col=1)
    fig.update_yaxes(showgrid=False, linecolor=PLOT_COLORS["grid"], row=1, col=2)
    fig.update_layout(title=dict(text="City Volume and GMV", x=0, xanchor="left", font=dict(size=14, color=PLOT_COLORS["navy"])))
    return fig


def customer_behavior_chart(delivered: pd.DataFrame, refunds: pd.DataFrame) -> go.Figure:
    behavior = []
    for period in ["Night", "Day"]:
        period_delivered = delivered[delivered["period"] == period]
        period_refunds = refunds[refunds["period"] == period]
        customer_counts = period_delivered.groupby("customer_id").size()
        delivered_gmv = period_delivered["gmv"].sum()
        refund_gmv = period_refunds["gmv"].abs().sum()
        behavior.append({
            "period": period,
            "customers": int(len(customer_counts)),
            "repeat_rate": 100 * customer_counts.ge(2).mean() if not customer_counts.empty else 0.0,
            "refund_rate": 100 * refund_gmv / delivered_gmv if delivered_gmv else 0.0,
        })
    summary = pd.DataFrame(behavior)

    fig = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=("Repeat customer rate", "Refunded GMV rate"),
        horizontal_spacing=0.12,
    )
    for period, color in [("Night", PLOT_COLORS["blue"]), ("Day", PLOT_COLORS["green"])]:
        row = summary[summary["period"] == period].iloc[0]
        fig.add_trace(go.Bar(
            x=[row["period"]],
            y=[row["repeat_rate"]],
            marker=dict(color=color, line=dict(width=0)),
            text=[f"{row['repeat_rate']:.1f}%"],
            textposition="outside",
            showlegend=False,
            hovertemplate="<b>%{x}</b><br>Repeat rate: %{y:.2f}%<extra></extra>",
        ), row=1, col=1)
        fig.add_trace(go.Bar(
            x=[row["period"]],
            y=[row["refund_rate"]],
            marker=dict(color=PLOT_COLORS["red"] if period == "Night" else PLOT_COLORS["slate"], line=dict(width=0)),
            text=[f"{row['refund_rate']:.2f}%"],
            textposition="outside",
            showlegend=False,
            hovertemplate="<b>%{x}</b><br>Refunded GMV rate: %{y:.2f}%<extra></extra>",
        ), row=1, col=2)
    fig.update_layout(
        height=350,
        showlegend=False,
        bargap=0.45,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, Arial, sans-serif", color=PLOT_COLORS["navy"], size=11),
        margin=dict(l=52, r=24, t=58, b=42),
        hoverlabel=dict(bgcolor="#FFFFFF", bordercolor=PLOT_COLORS["grid"], font=dict(size=12)),
        title=dict(text="Night vs Day Customer and Refund Behavior", x=0, xanchor="left", font=dict(size=14, color=PLOT_COLORS["navy"])),
    )
    fig.update_yaxes(title="% of customers", tickformat=".1f", gridcolor=PLOT_COLORS["grid"], zeroline=False, row=1, col=1)
    fig.update_yaxes(title="% of delivered GMV", tickformat=".2f", gridcolor=PLOT_COLORS["grid"], zeroline=False, row=1, col=2)
    fig.update_xaxes(showgrid=False, row=1, col=1)
    fig.update_xaxes(showgrid=False, row=1, col=2)
    return fig


def experiment_lift_chart(experiment_results: pd.DataFrame) -> go.Figure:
    metrics = [
        "Night conversion rate",
        "Night orders per assigned user",
        "Ordering frequency among night converters",
        "Night average order value per converter",
        "Contribution margin per assigned user",
    ]
    summary = experiment_results[experiment_results["metric"].isin(metrics)].copy()
    summary["absolute_difference"] = pd.to_numeric(summary["absolute_difference"], errors="coerce")
    summary["ci95_low"] = pd.to_numeric(summary["ci95_low"], errors="coerce")
    summary["ci95_high"] = pd.to_numeric(summary["ci95_high"], errors="coerce")
    summary["percentage_lift"] = pd.to_numeric(summary["percentage_lift"], errors="coerce")
    summary["metric"] = summary["metric"].str.replace(" per ", " / ", regex=False)

    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=summary["metric"],
        x=summary["absolute_difference"],
        orientation="h",
        marker=dict(
            color=[
                PLOT_COLORS["green"] if value >= 0 else PLOT_COLORS["red"]
                for value in summary["absolute_difference"]
            ],
            line=dict(width=0),
        ),
        text=[f"{value:+.1f}% relative lift" for value in summary["percentage_lift"]],
        textposition="outside",
        cliponaxis=False,
        error_x=dict(
            type="data",
            symmetric=False,
            array=(summary["ci95_high"] - summary["absolute_difference"]).tolist(),
            arrayminus=(summary["absolute_difference"] - summary["ci95_low"]).tolist(),
            color=PLOT_COLORS["slate"],
            thickness=1.5,
            width=5,
        ),
        customdata=summary["percentage_lift"],
        hovertemplate="<b>%{y}</b><br>Absolute difference: %{x:.4f}<br>Relative lift: %{customdata:+.2f}%<extra></extra>",
    ))
    fig.update_layout(
        height=420,
        showlegend=False,
        bargap=0.42,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, Arial, sans-serif", color=PLOT_COLORS["navy"], size=11),
        margin=dict(l=210, r=70, t=58, b=42),
        hoverlabel=dict(bgcolor="#FFFFFF", bordercolor=PLOT_COLORS["grid"], font=dict(size=12)),
        title=dict(text="Observed Treatment Difference with 95% CI", x=0, xanchor="left", font=dict(size=14, color=PLOT_COLORS["navy"])),
    )
    fig.update_xaxes(title="Absolute difference (treatment - control)", tickformat="+.3f", zeroline=True, zerolinewidth=2, zerolinecolor="#94A3B8", gridcolor=PLOT_COLORS["grid"])
    fig.update_yaxes(showgrid=False, autorange="reversed")
    return fig
