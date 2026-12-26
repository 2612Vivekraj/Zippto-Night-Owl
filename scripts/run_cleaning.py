from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.cleaning import (
    AUDIT_FIELDS,
    PROCESSED_DIR,
    RAW_DIR,
    CITY_MAPPING,
    clean_orders,
    read_csv,
    sha256,
    stage_raw_sources,
    write_csv,
)
from src.validation import before_after_validation, write_csv as write_validation_csv


SOURCE_FILES = [
    "orders.csv",
    "customers.csv",
    "stores.csv",
    "riders.csv",
    "experiment_assignment.csv",
    "cost_rider_by_hour.csv",
]


def main() -> None:
    staged_hashes = stage_raw_sources()
    raw_orders_fields, raw_orders = read_csv(RAW_DIR / "orders.csv")
    customer_fields, customers = read_csv(RAW_DIR / "customers.csv")
    store_fields, stores = read_csv(RAW_DIR / "stores.csv")
    rider_fields, riders = read_csv(RAW_DIR / "riders.csv")
    experiment_fields, experiments = read_csv(RAW_DIR / "experiment_assignment.csv")
    hour_fields, hour_costs = read_csv(RAW_DIR / "cost_rider_by_hour.csv")

    cleaned, delivered, refunds, cancelled, test_orders, audit, counts = clean_orders(raw_orders)

    # Canonicalize dimension city fields as a separate, auditable processed copy.
    for row in customers:
        row["city_original"] = row["city"]
        row["city"] = CITY_MAPPING.get(row["city"], row["city"])
    for row in stores:
        row["city_original"] = row["city"]
        row["city"] = CITY_MAPPING.get(row["city"], row["city"])
    for row in riders:
        row["city_original"] = row["city"]
        row["city"] = CITY_MAPPING.get(row["city"], row["city"])

    customer_ids = {row["customer_id"] for row in customers}
    store_ids = {row["store_id"] for row in stores}
    rider_ids = {row["rider_id"] for row in riders}
    summary, detail_rows = before_after_validation(
        raw_orders,
        cleaned,
        delivered,
        refunds,
        test_orders,
        audit,
        customer_ids,
        store_ids,
        rider_ids,
    )

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    cleaned_fields = raw_orders_fields + [
        "city_original",
        "created_at_original",
        "created_at_ist",
        "timestamp_action",
    ]
    write_csv(PROCESSED_DIR / "cleaned_orders.csv", cleaned_fields, cleaned)
    write_csv(
        PROCESSED_DIR / "delivered_orders.csv",
        cleaned_fields,
        delivered,
    )
    write_csv(
        PROCESSED_DIR / "refund_transactions.csv",
        cleaned_fields + ["refund_order_id", "original_order_id", "refund_link_status"],
        refunds,
    )
    write_csv(PROCESSED_DIR / "cancelled_orders.csv", cleaned_fields, cancelled)
    write_csv(PROCESSED_DIR / "test_orders.csv", cleaned_fields, test_orders)
    write_csv(PROCESSED_DIR / "transformation_audit.csv", AUDIT_FIELDS, audit)

    write_csv(PROCESSED_DIR / "customers.csv", customer_fields + ["city_original"], customers)
    write_csv(PROCESSED_DIR / "stores.csv", store_fields + ["city_original"], stores)
    write_csv(PROCESSED_DIR / "riders.csv", rider_fields + ["city_original"], riders)
    write_csv(PROCESSED_DIR / "experiment_assignment.csv", experiment_fields, experiments)
    write_csv(PROCESSED_DIR / "cost_rider_by_hour.csv", hour_fields, hour_costs)

    reports_dir = PROJECT_ROOT / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    validation_summary_path = reports_dir / "cleaning_validation_summary.csv"
    write_validation_csv(
        validation_summary_path,
        ["check", "affected_rows", "comparison_rows", "interpretation"],
        detail_rows,
    )

    city_rows = []
    raw_city_counts = __import__("collections").Counter(row["city"] for row in raw_orders)
    for raw_city in sorted(raw_city_counts):
        city_rows.append({
            "raw_city": raw_city,
            "canonical_city": CITY_MAPPING.get(raw_city, raw_city),
            "affected_rows": raw_city_counts[raw_city] if raw_city in CITY_MAPPING and CITY_MAPPING[raw_city] != raw_city else 0,
            "mapping_documented": "yes" if raw_city in CITY_MAPPING else "no",
        })

    report_path = reports_dir / "cleaning_validation_report.md"
    lines = [
        "# Before-and-After Cleaning Validation",
        "",
        "## Data preservation",
        "",
        "- Raw files remain under `data/raw/` and were staged by copying the existing source files.",
        "- Staging never deletes or rewrites the original root source files.",
        "- Only exact full-row duplicates are removed.",
        "- Repeated order IDs are not automatically deduplicated.",
        "- Refund rows remain separate and are linked to an original order ID by the `-R` suffix.",
        "",
        "## Before-and-after summary",
        "",
    ]
    lines.append("| Metric | Count |")
    lines.append("|---|---:|")
    for key in [
        "raw_rows",
        "exact_duplicate_extra_rows",
        "repeated_order_id_extra_rows",
        "conflicting_repeated_order_id_groups",
        "test_orders",
        "cleaned_non_test_rows",
        "delivered_orders",
        "refund_transactions",
        "missing_customer_relationship_rows",
        "missing_store_relationship_rows",
        "missing_rider_relationship_rows",
        "invalid_amount_rows",
        "negative_non_refund_gmv_rows",
        "invalid_delivered_duration_rows",
        "audit_entries",
    ]:
        lines.append(f"| {key} | {summary[key]:,} |")

    lines += [
        "",
        "## Cleaning counts",
        "",
        f"- UTC timestamps converted to IST: **{counts['utc_timestamps_converted']:,}**",
        f"- App timestamps preserved as IST: **{counts['existing_ist_timestamps_preserved']:,}**",
        f"- City variants normalized: **{counts['city_normalized_rows']:,}**",
        f"- Test orders quarantined: **{counts['test_orders_removed']:,}**",
        f"- Delivered orders output: **{counts['delivered_orders']:,}**",
        f"- Refund transactions output: **{counts['refund_transactions']:,}**",
        f"- Cancelled orders output: **{counts['cancelled_orders']:,}**",
        "",
        "## City mapping",
        "",
        "| Raw city | Canonical city | Rows affected | Mapping documented |",
        "|---|---|---:|---|",
    ]
    for row in city_rows:
        lines.append(
            f"| {row['raw_city']} | {row['canonical_city']} | {row['affected_rows']} | {row['mapping_documented']} |"
        )

    lines += [
        "",
        "## Validation checks",
        "",
        "| Check | Affected rows | Comparison rows | Interpretation |",
        "|---|---:|---:|---|",
    ]
    for row in detail_rows:
        lines.append(
            f"| {row['check']} | {row['affected_rows']} | {row['comparison_rows']} | {row['interpretation']} |"
        )

    lines += ["", "## Raw source hashes", "", "| Source | SHA-256 |", "|---|---|"]
    for name in sorted(staged_hashes):
        lines.append(f"| {name} | `{staged_hashes[name]}` |")
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    manifest = {
        "source_files": staged_hashes,
        "before_after": summary,
        "cleaning_counts": dict(counts),
        "city_mapping": CITY_MAPPING,
        "timestamp_policy": {
            "legacy_pos": "Z suffix is UTC; convert to Asia/Kolkata (+05:30)",
            "app": "timezone-naive app timestamps are preserved and marked IST",
        },
        "duplicate_policy": {
            "exact_duplicate": "Remove extra rows where every source column is equal.",
            "repeated_order_id": "Never remove solely because order_id repeats.",
            "refund_link": "Remove -R suffix to form original_order_id.",
        },
    }
    processed_files = sorted(PROCESSED_DIR.glob("*"))
    manifest["processed_files"] = {
        path.name: {"sha256": sha256(path), "bytes": path.stat().st_size}
        for path in processed_files
        if path.is_file()
    }
    (PROCESSED_DIR / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    print(json.dumps(manifest["before_after"], indent=2, sort_keys=True))
    print(f"Wrote processed data to {PROCESSED_DIR}")
    print(f"Wrote validation report to {report_path}")


if __name__ == "__main__":
    main()
