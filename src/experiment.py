from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.economics import reporting_horizon_from_orders
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
RAW_DIR = PROJECT_ROOT / "data" / "raw"
REPORTS_DIR = PROJECT_ROOT / "reports"
LAUNCH = pd.Timestamp("2026-09-28T00:00:00+05:30")
RANDOM_SEED = 20261223
BOOTSTRAP_RESAMPLES = 5000


def read_csv(name: str, directory: Path = PROCESSED_DIR) -> pd.DataFrame:
    return pd.read_csv(directory / name, dtype=str)


def wilson(successes: int, trials: int, alpha: float = 0.05) -> tuple[float, float]:
    if trials == 0:
        return (0.0, 0.0)
    z = stats.norm.ppf(1 - alpha / 2)
    p = successes / trials
    denominator = 1 + z * z / trials
    center = (p + z * z / (2 * trials)) / denominator
    half = z * ((p * (1 - p) / trials + z * z / (4 * trials * trials)) ** 0.5) / denominator
    return (max(0.0, center - half), min(1.0, center + half))


def bootstrap_difference(
    values_a: np.ndarray,
    values_b: np.ndarray,
    statistic,
    seed: int,
) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    diffs = []
    for _ in range(BOOTSTRAP_RESAMPLES):
        sample_a = rng.choice(values_a, size=len(values_a), replace=True)
        sample_b = rng.choice(values_b, size=len(values_b), replace=True)
        diffs.append(statistic(sample_a) - statistic(sample_b))
    lower, upper = np.quantile(diffs, [0.025, 0.975])
    return float(lower), float(upper)


def two_proportion_ztest(successes: list[int], trials: list[int]) -> tuple[float, float]:
    count_a, count_b = successes
    n_a, n_b = trials
    p_a = count_a / n_a
    p_b = count_b / n_b
    pooled = (count_a + count_b) / (n_a + n_b)
    se = (pooled * (1 - pooled) * (1 / n_a + 1 / n_b)) ** 0.5
    z = (p_a - p_b) / se if se else 0.0
    p_value = 2 * stats.norm.sf(abs(z))
    return z, p_value


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    assignment = read_csv("experiment_assignment.csv")
    customers = read_csv("customers.csv")
    delivered = read_csv("delivered_orders.csv")
    cleaned = read_csv("cleaned_orders.csv")
    rider_cost = read_csv("cost_rider_by_hour.csv", RAW_DIR)
    stores = read_csv("stores.csv")
    with (RAW_DIR / "cost_sheet.json").open("r", encoding="utf-8") as handle:
        cost = json.load(handle)

    numeric_delivered = delivered.copy()
    for column in ["gmv", "discount", "delivery_fee", "promised_minutes", "delivered_minutes"]:
        numeric_delivered[column] = pd.to_numeric(numeric_delivered[column], errors="coerce")
    numeric_delivered["timestamp"] = pd.to_datetime(
        numeric_delivered["created_at_ist"], format="ISO8601", utc=False
    )
    night = numeric_delivered[
        (numeric_delivered["timestamp"] >= LAUNCH)
        & (numeric_delivered["timestamp"].dt.hour >= 0)
        & (numeric_delivered["timestamp"].dt.hour < 4)
    ].copy()
    night["hour"] = night["timestamp"].dt.hour

    rider_lookup = dict(
        zip(rider_cost["hour"].astype(int), rider_cost["rider_cost_per_order"].astype(float))
    )
    night["rider_cost"] = night["hour"].map(rider_lookup)
    gross_margin = float(cost["gross_margin_on_goods"])
    packaging_cost = float(cost["packaging_cost_per_order"])
    night_store_cost = float(cost["night_store_cost_per_store_per_night_inr"])
    night["net_revenue"] = (
        gross_margin * (night["gmv"] - night["discount"]) + night["delivery_fee"]
    )
    night["variable_contribution"] = night["net_revenue"] - night["rider_cost"] - packaging_cost

    assigned = assignment.merge(
        customers[["customer_id", "city", "signup_date"]],
        on="customer_id",
        how="left",
    )
    assigned["signup_date"] = pd.to_datetime(assigned["signup_date"], errors="coerce")
    assigned["signup_before_launch"] = assigned["signup_date"].dt.tz_localize(None) < LAUNCH.tz_localize(None).normalize()

    night_by_customer = (
        night.groupby("customer_id")
        .agg(
            night_orders=("order_id", "count"),
            night_gmv=("gmv", "sum"),
            night_aov=("gmv", "mean"),
            night_variable_contribution=("variable_contribution", "sum"),
        )
        .reset_index()
    )

    customer_level = assigned.merge(night_by_customer, on="customer_id", how="left")
    customer_level[["night_orders", "night_gmv", "night_aov", "night_variable_contribution"]] = (
        customer_level[["night_orders", "night_gmv", "night_aov", "night_variable_contribution"]]
        .fillna(0)
    )
    customer_level["night_converter"] = customer_level["night_orders"].ge(1)

    cleaned["timestamp"] = pd.to_datetime(cleaned["created_at_ist"], format="ISO8601", utc=False)
    reporting_end, launch_nights = reporting_horizon_from_orders([cleaned])
    night_enabled_stores = int(
        stores["night_enabled"].apply(
            lambda value: value is True or str(value).strip().lower() == "true"
        ).sum()
    )
    total_store_night_cost = night_store_cost * night_enabled_stores * launch_nights
    assigned_by_group = customer_level.groupby("experiment_group").size()
    customer_level["allocated_store_cost"] = 0.0
    for group, n_users in assigned_by_group.items():
        customer_level.loc[
            customer_level["experiment_group"] == group,
            "allocated_store_cost",
        ] = total_store_night_cost / n_users
    customer_level["contribution_margin_per_assigned_user"] = (
        customer_level["night_variable_contribution"]
        - customer_level["allocated_store_cost"]
    )

    groups = ["free_delivery", "control"]
    results: list[dict[str, object]] = []

    # Randomization balance: city proportions and signup-before-launch.
    city_table = pd.crosstab(
        customer_level["city"],
        customer_level["experiment_group"],
        normalize="columns",
    )
    for city in sorted(city_table.index):
        a = city_table.loc[city, "free_delivery"]
        b = city_table.loc[city, "control"]
        results.append({
            "metric": f"Randomization balance - {city} share",
            "free_delivery": f"{a:.6f}",
            "control": f"{b:.6f}",
            "absolute_difference": f"{a-b:.6f}",
            "percentage_lift": "",
            "p_value": "",
            "ci95_low": "",
            "ci95_high": "",
            "method": "Descriptive share; chi-square at city level",
        })
    city_counts = pd.crosstab(customer_level["city"], customer_level["experiment_group"])
    chi2, balance_p, _, _ = stats.chi2_contingency(city_counts)
    results.append({
        "metric": "Randomization balance - city chi-square",
        "free_delivery": "",
        "control": "",
        "absolute_difference": "",
        "percentage_lift": "",
        "p_value": f"{balance_p:.10g}",
        "ci95_low": "",
        "ci95_high": "",
        "method": f"Pearson chi-square, statistic={chi2:.6f}",
    })

    signup_pivots = (
        customer_level.groupby("experiment_group")["signup_before_launch"].agg(["sum", "count"])
    )
    signup_free = float(signup_pivots.loc["free_delivery", "sum"] / signup_pivots.loc["free_delivery", "count"])
    signup_control = float(signup_pivots.loc["control", "sum"] / signup_pivots.loc["control", "count"])
    z_signup, signup_p = two_proportion_ztest(
        [
            int(signup_pivots.loc["free_delivery", "sum"]),
            int(signup_pivots.loc["control", "sum"]),
        ],
        [
            int(signup_pivots.loc["free_delivery", "count"]),
            int(signup_pivots.loc["control", "count"]),
        ],
    )
    results.append({
        "metric": "Randomization balance - signup before launch",
        "free_delivery": f"{signup_free:.6f}",
        "control": f"{signup_control:.6f}",
        "absolute_difference": f"{signup_free-signup_control:.6f}",
        "percentage_lift": f"{100*(signup_free/signup_control-1):.6f}" if signup_control else "",
        "p_value": f"{signup_p:.10g}",
        "ci95_low": "",
        "ci95_high": "",
        "method": "Two-proportion z-test",
    })

    # Customer-level core metrics.
    metric_values: dict[str, dict[str, np.ndarray]] = {}
    metric_values["night_converter"] = {
        group: customer_level.loc[
            customer_level["experiment_group"] == group, "night_converter"
        ].to_numpy(dtype=float)
        for group in groups
    }
    metric_values["night_orders_per_assigned_user"] = {
        group: customer_level.loc[
            customer_level["experiment_group"] == group, "night_orders"
        ].to_numpy(dtype=float)
        for group in groups
    }
    metric_values["ordering_frequency_active_users"] = {
        group: customer_level.loc[
            (customer_level["experiment_group"] == group)
            & (customer_level["night_orders"] > 0),
            "night_orders",
        ].to_numpy(dtype=float)
        for group in groups
    }
    metric_values["night_aov_by_user"] = {
        group: customer_level.loc[
            (customer_level["experiment_group"] == group)
            & (customer_level["night_orders"] > 0),
            "night_aov",
        ].to_numpy(dtype=float)
        for group in groups
    }
    metric_values["contribution_margin_per_assigned_user"] = {
        group: customer_level.loc[
            customer_level["experiment_group"] == group,
            "contribution_margin_per_assigned_user",
        ].to_numpy(dtype=float)
        for group in groups
    }

    # Conversion.
    conversion_a = int(metric_values["night_converter"]["free_delivery"].sum())
    conversion_b = int(metric_values["night_converter"]["control"].sum())
    n_a = len(metric_values["night_converter"]["free_delivery"])
    n_b = len(metric_values["night_converter"]["control"])
    p_a = conversion_a / n_a
    p_b = conversion_b / n_b
    z_conv, p_conv = two_proportion_ztest([conversion_a, conversion_b], [n_a, n_b])
    diff_conv = p_a - p_b
    se_conv = (p_a * (1-p_a)/n_a + p_b*(1-p_b)/n_b) ** 0.5
    conv_ci = (diff_conv - 1.96*se_conv, diff_conv + 1.96*se_conv)
    lift_conv = 100 * (p_a/p_b - 1)
    ci_low_a, ci_high_a = wilson(conversion_a, n_a)
    ci_low_b, ci_high_b = wilson(conversion_b, n_b)
    results.append({
        "metric": "Night conversion rate",
        "free_delivery": f"{p_a:.6f}",
        "control": f"{p_b:.6f}",
        "absolute_difference": f"{diff_conv:.6f}",
        "percentage_lift": f"{lift_conv:.6f}",
        "p_value": f"{p_conv:.10g}",
        "ci95_low": f"{conv_ci[0]:.6f}",
        "ci95_high": f"{conv_ci[1]:.6f}",
        "method": "Two-proportion z-test; 95% CI for absolute difference; Wilson group CIs",
    })

    # Mean metrics with customer bootstrap and Welch/permutation evidence.
    mean_specs = [
        ("Night orders per assigned user", "night_orders_per_assigned_user", "bootstrap mean difference"),
        ("Ordering frequency among night converters", "ordering_frequency_active_users", "bootstrap mean difference"),
        ("Night average order value per converter", "night_aov_by_user", "bootstrap mean difference"),
        ("Contribution margin per assigned user", "contribution_margin_per_assigned_user", "bootstrap mean difference"),
    ]
    for label, key, method in mean_specs:
        a = metric_values[key]["free_delivery"]
        b = metric_values[key]["control"]
        mean_a, mean_b = float(a.mean()), float(b.mean())
        diff_ci = bootstrap_difference(a, b, np.mean, RANDOM_SEED)
        t_stat, p_welch = stats.ttest_ind(a, b, equal_var=False, nan_policy="omit")
        lift = 100 * (mean_a/mean_b - 1) if mean_b != 0 else float("nan")
        results.append({
            "metric": label,
            "free_delivery": f"{mean_a:.6f}",
            "control": f"{mean_b:.6f}",
            "absolute_difference": f"{mean_a-mean_b:.6f}",
            "percentage_lift": f"{lift:.6f}" if np.isfinite(lift) else "",
            "p_value": f"{p_welch:.10g}",
            "ci95_low": f"{diff_ci[0]:.6f}",
            "ci95_high": f"{diff_ci[1]:.6f}",
            "method": f"{method}; Welch p-value={p_welch:.10g}; customer-level bootstrap CIs",
        })

    # Percentage lift for night orders per assigned user has a direct bootstrap CI.
    a_orders = metric_values["night_orders_per_assigned_user"]["free_delivery"]
    b_orders = metric_values["night_orders_per_assigned_user"]["control"]
    a_mean, b_mean = a_orders.mean(), b_orders.mean()
    rng = np.random.default_rng(RANDOM_SEED)
    lift_samples = [
        100 * (
            rng.choice(a_orders, len(a_orders), replace=True).mean()
            / rng.choice(b_orders, len(b_orders), replace=True).mean()
            - 1
        )
        for _ in range(BOOTSTRAP_RESAMPLES)
    ]
    lift_ci = np.quantile(lift_samples, [0.025, 0.975])

    # Week-by-week novelty effects.
    night["week"] = ((night["timestamp"] - LAUNCH).dt.days // 7 + 1).clip(lower=1)
    weeks = sorted(night["week"].unique())
    for week in weeks:
        week_orders = night[night["week"] == week]
        week_counts = week_orders.merge(
            assignment[["customer_id", "experiment_group"]],
            on="customer_id",
            how="left",
        ).groupby("experiment_group").size().to_dict()
        week_assigned = assigned.groupby("experiment_group").size()
        free_per_user = week_counts.get("free_delivery", 0) / week_assigned["free_delivery"]
        control_per_user = week_counts.get("control", 0) / week_assigned["control"]
        week_lift = 100 * (free_per_user/control_per_user - 1) if control_per_user else float("nan")

        converters_free = week_orders.merge(
            assignment[["customer_id", "experiment_group"]],
            on="customer_id",
            how="left",
        ).loc[
            lambda frame: frame["experiment_group"].eq("free_delivery"),
            "customer_id",
        ].nunique()
        converters_control = week_orders.merge(
            assignment[["customer_id", "experiment_group"]],
            on="customer_id",
            how="left",
        ).loc[
            lambda frame: frame["experiment_group"].eq("control"),
            "customer_id",
        ].nunique()
        success = [converters_free, converters_control]
        trials = [week_assigned["free_delivery"], week_assigned["control"]]
        _, week_p = two_proportion_ztest(success, trials)
        results.append({
            "metric": f"Week {week} - night orders per assigned user",
            "free_delivery": f"{free_per_user:.6f}",
            "control": f"{control_per_user:.6f}",
            "absolute_difference": f"{free_per_user-control_per_user:.6f}",
            "percentage_lift": f"{week_lift:.6f}",
            "p_value": f"{week_p:.10g}",
            "ci95_low": "",
            "ci95_high": "",
            "method": "Customer-level weekly converter two-proportion z-test",
        })

    # Assignment and sample-size summary added first.
    sample_rows = []
    for group in groups:
        frame = customer_level[customer_level["experiment_group"] == group]
        sample_rows.append({
            "metric": f"Sample size - {group}",
            "free_delivery": int(len(frame)) if group == "free_delivery" else "",
            "control": int(len(frame)) if group == "control" else "",
            "absolute_difference": "",
            "percentage_lift": "",
            "p_value": "",
            "ci95_low": "",
            "ci95_high": "",
            "method": "Assigned customer count",
        })
    results = sample_rows + results

    with (REPORTS_DIR / "experiment_results.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as handle:
        fieldnames = [
            "metric", "free_delivery", "control", "absolute_difference",
            "percentage_lift", "p_value", "ci95_low", "ci95_high", "method",
        ]
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    assigned_table = customer_level.groupby("experiment_group").agg(
        assigned_users=("customer_id", "count"),
        converters=("night_converter", "sum"),
        night_orders=("night_orders", "sum"),
    )

    report = [
        "# Free-Delivery Experiment Analysis",
        "",
        "## Hypotheses",
        "",
        "- **Primary hypothesis:** free delivery increases the proportion of assigned customers placing at least one night order since launch.",
        "- **Secondary hypotheses:** free delivery changes night orders per assigned user, night ordering frequency among converters, night AOV, and contribution margin per assigned user.",
        "- **Null hypothesis:** no population difference between randomized groups.",
        "",
        "## Experimental scope",
        "",
        "- Launch: 28 September 2026, 00:00 IST",
        "- Night window: 00:00 through 03:59:59 IST (hours 0-3)",
        "- Unit of assignment: `customer_id`",
        "- Unit of inference: customer",
        "- Individual orders are not treated as independent randomized users.",
        "- Only cleaned delivered night orders are used for outcome metrics.",
        "",
        "## Sample sizes",
        "",
        f"- Free delivery: **{len(customer_level[customer_level['experiment_group']=='free_delivery']):,} assigned users**",
        f"- Control: **{len(customer_level[customer_level['experiment_group']=='control']):,} assigned users**",
        f"- Free delivery converters: **{int(conversion_a):,}**",
        f"- Control converters: **{int(conversion_b):,}**",
        "",
        "## Methods",
        "",
        "- Randomization balance: city contingency-table chi-square and signup-balance proportion z-test.",
        "- Night conversion: customer-level indicator and two-proportion z-test.",
        "- Orders per assigned user and contribution margin: customer-level bootstrap of means, with Welch tests for supporting significance.",
        "- Ordering frequency: bootstrap of mean night orders among customers with at least one night order.",
        "- AOV: customer-level mean AOV among converters, bootstrap and Welch test.",
        "- Percentage lift: `(free mean / control mean - 1) × 100`; bootstrap 95% CI was calculated for orders per assigned user.",
        "- Week-by-week: calendar week after launch, based on each customer's assigned group.",
        "",
        "## Main estimates",
        "",
        "| Metric | Free delivery | Control | Absolute difference | Lift | 95% CI | P-value |",
        "|---|---:|---:|---:|---:|---|---:|",
    ]
    for row in results:
        if row["metric"] in {
            "Night conversion rate",
            "Night orders per assigned user",
            "Ordering frequency among night converters",
            "Night average order value per converter",
            "Contribution margin per assigned user",
        }:
            ci = (
                f"[{row['ci95_low']}, {row['ci95_high']}]"
                if row["ci95_low"] else "Not reported"
            )
            report.append(
                f"| {row['metric']} | {row['free_delivery']} | {row['control']} "
                f"| {row['absolute_difference']} | {row['percentage_lift']} | {ci} | {row['p_value']} |"
            )

    report += [
        "",
        "## Statistical results",
        "",
        f"- Night conversion: free **{p_a:.6f}**, control **{p_b:.6f}**, absolute difference **{diff_conv:.6f}**, lift **{lift_conv:.6f}%**, p={p_conv:.10g}, 95% CI [{conv_ci[0]:.6f}, {conv_ci[1]:.6f}].",
        f"- Night orders per assigned user: free **{a_mean:.6f}**, control **{b_mean:.6f}**, 95% lift CI [{lift_ci[0]:.6f}%, {lift_ci[1]:.6f}%].",
        f"- City balance chi-square p-value: **{balance_p:.10g}**.",
        f"- Allocated contribution store cost: **{total_store_night_cost:,.2f} INR** across **{launch_nights}** night-calendar dates and **{night_enabled_stores}** night-enabled stores.",
        "",
        "## Week-by-week novelty effects",
        "",
        "See `experiment_results.csv` for weekly night orders per assigned user and weekly converter p-values.",
        "",
        "## Limitations",
        "",
        "- Assignment balance should be interpreted as an observed-randomization check, not proof of perfect randomization.",
        "- Repeated night orders are aggregated to the assigned customer.",
        "- AOV is estimated among night converters and can be influenced by selection into conversion.",
        "- Contribution margin uses observed order-variable costs and an allocation of store-night cost across assigned users; it is not a fully attributable customer profit.",
        "- The dataset has no post-exposure revenue or covariate log beyond the available assignment and customer dimensions.",
        "- Weekly analyses are exploratory and multiple comparisons were not adjusted.",
        "",
        "## Business interpretation",
        "",
        "The experiment supports an estimate of incremental night orders and conversion under the randomized assignment. "
        "The magnitude and uncertainty determine practical impact; p-values alone do not establish operational value.",
        "",
        "No result beyond the experimental design is claimed to be caused without meeting the assumptions of valid randomization and no interference.",
        "",
    ]
    (REPORTS_DIR / "experiment_analysis.md").write_text("\n".join(report), encoding="utf-8")

    print(json.dumps({
        "sample_sizes": assigned_table.to_dict("index"),
        "conversion_free": p_a,
        "conversion_control": p_b,
        "conversion_lift_pct": lift_conv,
        "conversion_p_value": p_conv,
        "conversion_ci": conv_ci,
        "orders_per_user_free": float(a_mean),
        "orders_per_user_control": float(b_mean),
        "orders_per_user_lift_ci": lift_ci.tolist(),
        "city_balance_p": balance_p,
        "launch_nights": launch_nights,
    }, indent=2))


if __name__ == "__main__":
    main()
