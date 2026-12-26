from __future__ import annotations

import csv
import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.economics import is_night_timestamp, reporting_horizon_from_orders, variable_contribution
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
RAW_DIR = PROJECT_ROOT / "data" / "raw"
REPORTS_DIR = PROJECT_ROOT / "reports"
LAUNCH = pd.Timestamp("2026-09-28T00:00:00+05:30")


def read_csv(name: str, directory: Path = PROCESSED_DIR) -> pd.DataFrame:
    return pd.read_csv(directory / name, dtype=str)


def numeric(frame: pd.DataFrame, column: str) -> pd.Series:
    return pd.to_numeric(frame[column], errors="coerce")


def to_float(value: object) -> float:
    return float(value)


def reconcile(label: str, python_value: object, sql_value: object, tolerance: float = 1e-5) -> None:
    if isinstance(python_value, float) or isinstance(sql_value, float):
        if abs(float(python_value) - float(sql_value)) > tolerance:
            raise RuntimeError(f"{label} mismatch: Python={python_value}, SQL={sql_value}")
    elif python_value != sql_value:
        raise RuntimeError(f"{label} mismatch: Python={python_value}, SQL={sql_value}")


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    delivered = read_csv("delivered_orders.csv")
    refunds = read_csv("refund_transactions.csv")
    cleaned = read_csv("cleaned_orders.csv")
    test_orders = read_csv("test_orders.csv")
    stores = read_csv("stores.csv")
    customers = read_csv("customers.csv")
    experiment = read_csv("experiment_assignment.csv")
    rider_cost = read_csv("cost_rider_by_hour.csv", RAW_DIR)
    raw_orders = read_csv("orders.csv", RAW_DIR)

    with (RAW_DIR / "cost_sheet.json").open("r", encoding="utf-8") as handle:
        cost = json.load(handle)

    delivered["timestamp"] = pd.to_datetime(delivered["created_at_ist"], format="ISO8601", utc=False)
    refunds["timestamp"] = pd.to_datetime(refunds["created_at_ist"], format="ISO8601", utc=False)
    cleaned["timestamp"] = pd.to_datetime(cleaned["created_at_ist"], format="ISO8601", utc=False)
    for column in ["gmv", "discount", "delivery_fee", "promised_minutes", "delivered_minutes"]:
        delivered[column] = numeric(delivered, column)
    for column in ["gmv"]:
        refunds[column] = numeric(refunds, column)

    delivered_since = delivered[delivered["timestamp"] >= LAUNCH].copy()
    refunds_since = refunds[refunds["timestamp"] >= LAUNCH].copy()

    delivered_since["hour"] = delivered_since["timestamp"].dt.hour
    delivered_since["period"] = delivered_since["hour"].apply(
        lambda hour: "night" if 0 <= hour < 4 else "day"
    )

    # Load into SQLite for independent executable-query validation.
    connection = sqlite3.connect(":memory:")
    delivered.to_sql("delivered_orders", connection, index=False, if_exists="replace")
    refunds.to_sql("refund_transactions", connection, index=False, if_exists="replace")
    cleaned.to_sql("cleaned_orders", connection, index=False, if_exists="replace")
    stores.to_sql("stores", connection, index=False, if_exists="replace")
    customers.to_sql("customers", connection, index=False, if_exists="replace")
    experiment.to_sql("experiment_assignment", connection, index=False, if_exists="replace")
    rider_cost.to_sql("rider_cost_by_hour", connection, index=False, if_exists="replace")
    raw_orders.to_sql("raw_orders", connection, index=False, if_exists="replace")

    sql_file = (PROJECT_ROOT / "sql" / "02_business_questions.sql").read_text(encoding="utf-8")
    statements = [statement.strip() for statement in sql_file.split(";") if statement.strip()]

    question_positions = {
        "01": 0,
        "02": 1,
        "03": 2,
        "04": 3,
        "05": 4,
        "06": 5,
        "07": 6,
        "08": 7,
        "09": 8,
        "10": 9,
        "11": 10,
        "12": 11,
    }

    sql_results: dict[str, list[tuple[object, ...]]] = {}
    for name, position in question_positions.items():
        sql_results[name] = [tuple(row) for row in connection.execute(statements[position]).fetchall()]

    # 1. Delivered orders.
    delivered_count = int(len(delivered))
    reconcile("Q1 delivered orders", delivered_count, int(sql_results["01"][0][0]))

    # 2. Net GMV by city since launch.
    net_gmv = (
        pd.concat([
            delivered_since[["city", "gmv"]],
            refunds_since.rename(columns={"gmv": "gmv"})[["city", "gmv"]],
        ], ignore_index=True)
        .groupby("city", as_index=False)["gmv"]
        .sum()
        .sort_values(["gmv", "city"], ascending=[False, True])
    )
    net_gmv["rank"] = net_gmv["gmv"].rank(method="min", ascending=False).astype(int)
    sql_q2 = pd.DataFrame(sql_results["02"], columns=["city", "net_gmv", "rank"])
    python_gmv_map = dict(zip(net_gmv["city"], net_gmv["gmv"].round(2)))
    sql_gmv_map = dict(zip(sql_q2["city"], sql_q2["net_gmv"].astype(float)))
    reconcile("Q2 net GMV city set", set(python_gmv_map), set(sql_gmv_map))
    for city in python_gmv_map:
        reconcile(f"Q2 net GMV {city}", python_gmv_map[city], sql_gmv_map[city])

    # 3. Night share.
    night_count = int(delivered_since["period"].eq("night").sum())
    night_share = 100.0 * night_count / len(delivered_since)
    reconcile("Q3 night share", round(night_share, 6), round(float(sql_results["03"][0][0]), 6), 1e-5)

    # 4. AOV.
    aov = delivered_since.groupby("period")["gmv"].mean()
    sql_q4 = {row[0]: float(row[1]) for row in sql_results["04"]}
    for period in ["night", "day"]:
        reconcile(f"Q4 {period} AOV", round(float(aov[period]), 6), round(sql_q4[period], 6))

    # 5. On-time percentage.
    valid_delivered = delivered_since.dropna(subset=["delivered_minutes", "promised_minutes"])
    on_time = (
        valid_delivered.assign(on_time=valid_delivered["delivered_minutes"] <= valid_delivered["promised_minutes"])
        .groupby("period")["on_time"]
        .mean()
        * 100.0
    )
    sql_q5 = {row[0]: float(row[1]) for row in sql_results["05"]}
    for period in ["night", "day"]:
        reconcile(f"Q5 {period} on-time", round(float(on_time[period]), 6), round(sql_q5[period], 6))

    # 6. Contribution margin per order.
    gross_margin = float(cost["gross_margin_on_goods"])
    packaging_cost = float(cost["packaging_cost_per_order"])
    night_store_cost = float(cost["night_store_cost_per_store_per_night_inr"])
    rider_lookup = dict(zip(rider_cost["hour"].astype(int), rider_cost["rider_cost_per_order"].astype(float)))
    variable_margin = (
        gross_margin * (delivered_since["gmv"] - delivered_since["discount"])
        + delivered_since["delivery_fee"]
        - packaging_cost
        - delivered_since["hour"].map(rider_lookup)
    )

    reporting_end, launch_nights = reporting_horizon_from_orders([cleaned, refunds, delivered])
    night_enabled_store_count = int(
        stores["night_enabled"].apply(
            lambda value: value is True or str(value).strip().lower() == "true"
        ).sum()
    )
    total_allocated_night_store_cost = night_store_cost * night_enabled_store_count * launch_nights
    night_count = int(delivered_since["period"].eq("night").sum())
    day_count = int(delivered_since["period"].eq("day").sum())
    cm = {}
    cm["night"] = (
        variable_margin[delivered_since["period"] == "night"].mean()
        - total_allocated_night_store_cost / night_count
    )
    cm["day"] = variable_margin[delivered_since["period"] == "day"].mean()
    sql_q6 = {row[0]: float(row[1]) for row in sql_results["06"]}
    for period in ["night", "day"]:
        reconcile(f"Q6 {period} contribution margin", round(float(cm[period]), 6), round(sql_q6[period], 6))

    # 7. Worst city night contribution margin.
    night_orders = delivered_since[delivered_since["period"] == "night"].copy()
    night_orders["variable_margin"] = (
        gross_margin * (night_orders["gmv"] - night_orders["discount"])
        + night_orders["delivery_fee"]
        - packaging_cost
        - night_orders["hour"].map(rider_lookup)
    )
    city_cm = night_orders.groupby("city").agg(
        average_variable_margin=("variable_margin", "mean"),
        night_orders=("order_id", "count"),
    )
    enabled_by_city = stores.assign(
        night_enabled=stores["night_enabled"].apply(
            lambda value: value is True or str(value).strip().lower() == "true"
        )
    ).groupby("city")["night_enabled"].sum()
    city_cm["margin"] = city_cm["average_variable_margin"] - (
        night_store_cost * enabled_by_city.reindex(city_cm.index) * launch_nights
        / city_cm["night_orders"]
    )
    worst_city = city_cm["margin"].idxmin()
    worst_margin = float(city_cm.loc[worst_city, "margin"])
    sql_q7 = sql_results["07"][0]
    reconcile("Q7 worst city", worst_city, str(sql_q7[0]))
    reconcile("Q7 worst city margin", round(worst_margin, 6), round(float(sql_q7[1]), 6))

    # 8. Night repeat rate.
    night_customer_counts = night_orders.groupby("customer_id").size()
    repeat_rate = 100.0 * night_customer_counts.ge(2).sum() / len(night_customer_counts)
    reconcile("Q8 repeat rate", round(repeat_rate, 6), round(float(sql_results["08"][0][0]), 6))

    # 9. Refund rate.
    refund_rates = {}
    refunds_since["hour"] = refunds_since["timestamp"].dt.hour
    refunds_since["period"] = refunds_since["hour"].apply(
        lambda hour: "night" if 0 <= hour < 4 else "day"
    )
    sql_q9 = {row[0]: float(row[1]) for row in sql_results["09"]}
    for period in ["night", "day"]:
        delivered_gmv = delivered_since.loc[delivered_since["period"] == period, "gmv"].sum()
        refunded_gmv = refunds_since.loc[
            refunds_since["period"] == period, "gmv"
        ].abs().sum()
        refund_rates[period] = 100.0 * refunded_gmv / delivered_gmv
        reconcile(
            f"Q9 {period} refund rate",
            round(refund_rates[period], 6),
            round(sql_q9[period], 6),
        )

    # 10. Duplicate rows removed.
    exact_duplicate_count = (
        raw_orders.groupby(list(raw_orders.columns), dropna=False)
        .size()
        .sub(1)
        .clip(lower=0)
        .sum()
    )
    duplicate_count = int(exact_duplicate_count)
    reconcile("Q10 duplicates", duplicate_count, int(sql_results["10"][0][0]))

    # 11. Raw UTC rows.
    utc_count = int(raw_orders["created_at"].str.endswith("Z").sum())
    reconcile("Q11 UTC rows", utc_count, int(sql_results["11"][0][0]))

    # 12. Experiment.
    experiment_nights = (
        night_orders.merge(experiment, on="customer_id", how="inner")
        .groupby("experiment_group")
        .size()
    )
    assigned_counts = experiment.groupby("experiment_group").size()
    free_per_user = float(experiment_nights.get("free_delivery", 0) / assigned_counts["free_delivery"])
    control_per_user = float(experiment_nights.get("control", 0) / assigned_counts["control"])
    lift = 100.0 * (free_per_user / control_per_user - 1)
    sql_q12 = sql_results["12"][0]
    reconcile("Q12 free per user", round(free_per_user, 6), round(float(sql_q12[0]), 6))
    reconcile("Q12 control per user", round(control_per_user, 6), round(float(sql_q12[1]), 6))
    reconcile("Q12 lift", round(lift, 6), round(float(sql_q12[2]), 6))

    net_gmv_rows = [
        {
            "metric": f"Net GMV - {row['city']}",
            "result": round(float(row["gmv"]), 2),
            "unit": "INR",
            "sql_reference": "sql/02_business_questions.sql#Q2",
        }
        for _, row in net_gmv.iterrows()
    ]
    answers = [
        {"metric": "Cleaned delivered orders", "result": delivered_count, "unit": "orders", "sql_reference": "sql/02_business_questions.sql#Q1"},
        *net_gmv_rows,
        {"metric": "Night order share since launch", "result": round(night_share, 6), "unit": "percent", "sql_reference": "sql/02_business_questions.sql#Q3"},
        {"metric": "Night average order value", "result": round(float(aov["night"]), 6), "unit": "INR", "sql_reference": "sql/02_business_questions.sql#Q4"},
        {"metric": "Day average order value", "result": round(float(aov["day"]), 6), "unit": "INR", "sql_reference": "sql/02_business_questions.sql#Q4"},
        {"metric": "Night on-time percentage", "result": round(float(on_time["night"]), 6), "unit": "percent", "sql_reference": "sql/02_business_questions.sql#Q5"},
        {"metric": "Day on-time percentage", "result": round(float(on_time["day"]), 6), "unit": "percent", "sql_reference": "sql/02_business_questions.sql#Q5"},
        {"metric": "Night contribution margin per order", "result": round(float(cm["night"]), 6), "unit": "INR per order", "sql_reference": "sql/02_business_questions.sql#Q6"},
        {"metric": "Day contribution margin per order", "result": round(float(cm["day"]), 6), "unit": "INR per order", "sql_reference": "sql/02_business_questions.sql#Q6"},
        {"metric": "Worst night contribution margin city", "result": worst_city, "unit": "city", "sql_reference": "sql/02_business_questions.sql#Q7"},
        {"metric": "Worst night contribution margin per order", "result": round(worst_margin, 6), "unit": "INR per night order", "sql_reference": "sql/02_business_questions.sql#Q7"},
        {"metric": "Night repeat rate", "result": round(repeat_rate, 6), "unit": "percent", "sql_reference": "sql/02_business_questions.sql#Q8"},
        {"metric": "Night refund rate", "result": round(refund_rates["night"], 6), "unit": "percent", "sql_reference": "sql/02_business_questions.sql#Q9"},
        {"metric": "Day refund rate", "result": round(refund_rates["day"], 6), "unit": "percent", "sql_reference": "sql/02_business_questions.sql#Q9"},
        {"metric": "Duplicate order rows removed", "result": duplicate_count, "unit": "rows", "sql_reference": "sql/02_business_questions.sql#Q10"},
        {"metric": "Raw UTC timestamp rows", "result": utc_count, "unit": "rows", "sql_reference": "sql/02_business_questions.sql#Q11"},
        {"metric": "Free-delivery night orders per assigned user", "result": round(free_per_user, 6), "unit": "orders per assigned user", "sql_reference": "sql/02_business_questions.sql#Q12"},
        {"metric": "Control night orders per assigned user", "result": round(control_per_user, 6), "unit": "orders per assigned user", "sql_reference": "sql/02_business_questions.sql#Q12"},
        {"metric": "Free-delivery versus control lift", "result": round(lift, 6), "unit": "percent", "sql_reference": "sql/02_business_questions.sql#Q12"},
    ]

    with (REPORTS_DIR / "12_business_answers.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["metric", "result", "unit", "sql_reference"])
        writer.writeheader()
        writer.writerows(answers)

    lines = [
        "# 12 Business Answers",
        "",
        "Validated using independent Python calculations and the executable SQL in `sql/02_business_questions.sql`. "
        "Night means 00:00 through 03:59:59 IST (hours 0-3). Since launch means 2026-09-28 00:00:00 IST.",
        "",
        "| Metric | Result | Unit | SQL reference |",
        "|---|---:|---|---|",
    ]
    for answer in answers:
        lines.append(
            f"| {answer['metric']} | {answer['result']} | {answer['unit']} | `{answer['sql_reference']}` |"
        )

    lines += [
        "",
        "## Validation",
        "",
        "- Every answer was reconciled against a separate Python calculation.",
        "- Refund GMV is treated as negative GMV.",
        "- Refund transactions are not included in delivered-order counts or AOV denominators.",
        f"- Night store cost includes {night_enabled_store_count} night-enabled stores over {launch_nights} eligible launch nights at INR {night_store_cost:,.2f} per store-night.",
        f"- Total allocated night store cost is INR {total_allocated_night_store_cost:,.2f}; it is divided across {night_count} night delivered orders.",
        "",
    ]
    (REPORTS_DIR / "12_business_answers.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(json.dumps({
        "net_gmv": net_gmv.round(2).to_dict("records"),
        "night_share_pct": round(night_share, 6),
        "aov": {key: round(float(value), 6) for key, value in aov.items()},
        "on_time_pct": {key: round(float(value), 6) for key, value in on_time.items()},
        "contribution_margin": {key: round(float(value), 6) for key, value in cm.items()},
        "worst_city": worst_city,
        "worst_margin": round(worst_margin, 6),
        "repeat_rate": round(repeat_rate, 6),
        "refund_rates": {key: round(float(value), 6) for key, value in refund_rates.items()},
        "experiment": {
            "free_per_user": round(free_per_user, 6),
            "control_per_user": round(control_per_user, 6),
            "lift_pct": round(lift, 6),
        },
    }, indent=2))
    print(f"Wrote reports to {REPORTS_DIR}")


if __name__ == "__main__":
    main()
