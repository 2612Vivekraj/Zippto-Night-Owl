from __future__ import annotations

import csv
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        return list(reader.fieldnames or []), list(reader)


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def decimal_value(value: str) -> Decimal | None:
    try:
        return Decimal((value or "").strip())
    except (InvalidOperation, AttributeError):
        return None


def before_after_validation(
    raw_orders: list[dict[str, str]],
    cleaned: list[dict[str, object]],
    delivered: list[dict[str, object]],
    refunds: list[dict[str, object]],
    test_rows: list[dict[str, object]],
    audit_rows: list[dict[str, object]],
    customer_ids: set[str],
    store_ids: set[str],
    rider_ids: set[str],
) -> tuple[dict[str, int | str], list[dict[str, object]]]:
    exact_counts = Counter(tuple(sorted(row.items())) for row in raw_orders)
    exact_duplicate_extra = sum(count - 1 for count in exact_counts.values() if count > 1)

    repeated_groups = Counter(row["order_id"] for row in raw_orders)
    repeated_extra = sum(count - 1 for count in repeated_groups.values() if count > 1)
    conflicting = 0
    for order_id, count in repeated_groups.items():
        if count > 1:
            records = {tuple(sorted(row.items())) for row in raw_orders if row["order_id"] == order_id}
            if len(records) > 1:
                conflicting += 1

    missing_customer_rows = sum(row["customer_id"] not in customer_ids for row in cleaned)
    missing_store_rows = sum(row["store_id"] not in store_ids for row in cleaned)
    missing_rider_rows = sum(row["rider_id"] not in rider_ids for row in cleaned)

    invalid_amounts = 0
    negative_nonrefund_gmv = 0
    invalid_durations = 0
    for row in cleaned:
        gmv = decimal_value(str(row["gmv"]))
        discount = decimal_value(str(row["discount"]))
        fee = decimal_value(str(row["delivery_fee"]))
        promised = decimal_value(str(row["promised_minutes"]))
        delivered_minutes = decimal_value(str(row.get("delivered_minutes", "")))
        if gmv is None or discount is None or fee is None or promised is None:
            invalid_amounts += 1
        if gmv is not None and gmv < 0 and row["status"] != "REFUNDED":
            negative_nonrefund_gmv += 1
        if row["status"] == "DELIVERED" and delivered_minutes is None:
            invalid_durations += 1
        if delivered_minutes is not None and delivered_minutes < 0:
            invalid_durations += 1

    summary: dict[str, int | str] = {
        "raw_rows": len(raw_orders),
        "exact_duplicate_extra_rows": exact_duplicate_extra,
        "repeated_order_id_extra_rows": repeated_extra,
        "conflicting_repeated_order_id_groups": conflicting,
        "test_orders": len(test_rows),
        "cleaned_non_test_rows": len(cleaned),
        "delivered_orders": len(delivered),
        "refund_transactions": len(refunds),
        "missing_customer_relationship_rows": missing_customer_rows,
        "missing_store_relationship_rows": missing_store_rows,
        "missing_rider_relationship_rows": missing_rider_rows,
        "invalid_amount_rows": invalid_amounts,
        "negative_non_refund_gmv_rows": negative_nonrefund_gmv,
        "invalid_delivered_duration_rows": invalid_durations,
        "audit_entries": len(audit_rows),
    }

    delivered_ids = {str(row["order_id"]) for row in delivered}
    refund_linked = 0
    refund_unlinked = 0
    refund_id_collisions = 0
    for refund in refunds:
        base = str(refund["original_order_id"])
        if refund["refund_link_status"] == "linked_suffix" and base in delivered_ids:
            refund_linked += 1
        elif refund["refund_link_status"] == "linked_suffix":
            refund_unlinked += 1
        else:
            refund_unlinked += 1
        if str(refund["refund_order_id"]) in delivered_ids:
            refund_id_collisions += 1

    checks = [
        ("refund_linked_to_delivered_id", refund_linked, len(refunds), "Refund suffix base matches a delivered order ID."),
        ("refund_unlinked", refund_unlinked, len(refunds), "Refund has no matching delivered base order ID."),
        ("refund_id_collisions", refund_id_collisions, len(refunds), "Refund suffix ID collides with a delivered order ID."),
        ("missing_customer_relationship_rows", missing_customer_rows, len(cleaned), "Cleaned rows with no customer dimension match."),
        ("missing_store_relationship_rows", missing_store_rows, len(cleaned), "Cleaned rows with no store dimension match."),
        ("missing_rider_relationship_rows", missing_rider_rows, len(cleaned), "Cleaned rows with no rider dimension match."),
        ("invalid_amount_rows", invalid_amounts, len(cleaned), "Cleaned rows with invalid numeric amount fields."),
        ("invalid_delivered_duration_rows", invalid_durations, len(delivered), "Delivered rows with missing or negative durations."),
    ]
    detail_rows = [
        {
            "check": check,
            "affected_rows": affected,
            "comparison_rows": comparison,
            "interpretation": interpretation,
        }
        for check, affected, comparison, interpretation in checks
    ]
    return summary, detail_rows
