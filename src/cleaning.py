from __future__ import annotations

import csv
import hashlib
import json
import shutil
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

CITY_MAPPING = {
    "Bengaluru": "Bengaluru",
    "bengaluru ": "Bengaluru",
    "Bangalore": "Bengaluru",
    "BLR": "Bengaluru",
    "Mumbai": "Mumbai",
    "mumbai": "Mumbai",
    "Bombay": "Mumbai",
    "Gurugram": "Gurugram",
    "gurugram": "Gurugram",
    "Gurgaon": "Gurugram",
    "Hyderabad": "Hyderabad",
    "hyderabad ": "Hyderabad",
    "Hyd": "Hyderabad",
}

IST = timezone(timedelta(hours=5, minutes=30))
AUDIT_FIELDS = [
    "raw_row_number",
    "order_id",
    "action",
    "reason",
    "original_city",
    "canonical_city",
    "original_created_at",
    "created_at_ist",
    "timestamp_action",
    "source_system",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError(f"CSV has no header: {path}")
        return list(reader.fieldnames), list(reader)


def write_csv(path: Path, fieldnames: list[str], rows: Iterable[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def stage_raw_sources() -> dict[str, str]:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    source_names = [
        "cost_sheet.json",
        "cost_rider_by_hour.csv",
        "customers.csv",
        "experiment_assignment.csv",
        "orders.csv",
        "riders.csv",
        "stores.csv",
    ]
    staged_hashes: dict[str, str] = {}
    for name in source_names:
        source = RAW_DIR / name
        destination = RAW_DIR / name
        if not source.exists():
            raise FileNotFoundError(f"Required source file is missing: {source}")
        if destination.exists():
            if sha256(source) != sha256(destination):
                raise RuntimeError(f"Refusing to replace changed raw staging file: {destination}")
        else:
            shutil.copy2(source, destination)
        staged_hashes[name] = sha256(destination)
    return staged_hashes


def normalize_city(value: str) -> tuple[str, bool]:
    if value in CITY_MAPPING:
        canonical = CITY_MAPPING[value]
        return canonical, canonical != value
    return value, False


def normalize_timestamp(row: dict[str, str]) -> tuple[str, str]:
    raw = row["created_at"].strip()
    if not raw:
        return "", "missing"
    if row["source_system"] == "legacy_pos" and raw.endswith("Z"):
        try:
            utc = datetime.fromisoformat(raw[:-1] + "+00:00")
            ist = utc.astimezone(IST)
            return ist.isoformat(timespec="seconds"), "utc_converted_to_ist"
        except ValueError:
            return raw, "invalid"
    if row["source_system"] == "app":
        try:
            ist = datetime.strptime(raw, "%Y-%m-%d %H:%M:%S").replace(tzinfo=IST)
            return ist.isoformat(timespec="seconds"), "existing_app_timestamp_preserved_as_ist"
        except ValueError:
            return raw, "invalid"
    try:
        parsed = datetime.fromisoformat(raw)
        if parsed.tzinfo is not None:
            ist = parsed.astimezone(IST)
            return ist.isoformat(timespec="seconds"), "timezone_suffix_converted_to_ist"
        ist = parsed.replace(tzinfo=IST)
        return ist.isoformat(timespec="seconds"), "timezone_naive_preserved_as_ist"
    except ValueError:
        return raw, "invalid"


def clean_orders(raw_orders: list[dict[str, str]]) -> tuple[
    list[dict[str, object]],
    list[dict[str, object]],
    list[dict[str, object]],
    list[dict[str, object]],
    list[dict[str, object]],
    list[dict[str, object]],
    Counter[str],
]:
    exact_seen: set[tuple[tuple[str, str], ...]] = set()
    cleaned: list[dict[str, object]] = []
    delivered: list[dict[str, object]] = []
    refunds: list[dict[str, object]] = []
    cancelled: list[dict[str, object]] = []
    test_rows: list[dict[str, object]] = []
    audit: list[dict[str, object]] = []
    counts: Counter[str] = Counter()

    for raw_row_number, row in enumerate(raw_orders, start=2):
        signature = tuple(sorted(row.items()))
        canonical_city, city_changed = normalize_city(row["city"])
        created_at_ist, timestamp_action = normalize_timestamp(row)
        working = dict(row)
        working["city_original"] = row["city"]
        working["city"] = canonical_city
        working["created_at_original"] = row["created_at"]
        working["created_at_ist"] = created_at_ist
        working["timestamp_action"] = timestamp_action

        if signature in exact_seen:
            counts["exact_duplicate_extra_rows"] += 1
            audit.append({
                "raw_row_number": raw_row_number,
                "order_id": row["order_id"],
                "action": "removed_exact_duplicate",
                "reason": "Full source row is identical to an earlier occurrence.",
                "original_city": row["city"],
                "canonical_city": canonical_city,
                "original_created_at": row["created_at"],
                "created_at_ist": created_at_ist,
                "timestamp_action": timestamp_action,
                "source_system": row["source_system"],
            })
            continue
        exact_seen.add(signature)

        if city_changed:
            counts["city_normalized_rows"] += 1
            audit.append({
                "raw_row_number": raw_row_number,
                "order_id": row["order_id"],
                "action": "city_normalized",
                "reason": "City variant is mapped in the documented city mapping.",
                "original_city": row["city"],
                "canonical_city": canonical_city,
                "original_created_at": row["created_at"],
                "created_at_ist": created_at_ist,
                "timestamp_action": timestamp_action,
                "source_system": row["source_system"],
            })

        if timestamp_action in {"utc_converted_to_ist", "timezone_suffix_converted_to_ist"}:
            counts["utc_timestamps_converted"] += 1
            audit.append({
                "raw_row_number": raw_row_number,
                "order_id": row["order_id"],
                "action": "timestamp_converted",
                "reason": "Source timestamp has UTC evidence and was converted to IST.",
                "original_city": row["city"],
                "canonical_city": canonical_city,
                "original_created_at": row["created_at"],
                "created_at_ist": created_at_ist,
                "timestamp_action": timestamp_action,
                "source_system": row["source_system"],
            })
        elif timestamp_action == "existing_app_timestamp_preserved_as_ist":
            counts["existing_ist_timestamps_preserved"] += 1

        if row["is_test"].strip().lower() == "true":
            counts["test_orders_removed"] += 1
            test_rows.append(working)
            audit.append({
                "raw_row_number": raw_row_number,
                "order_id": row["order_id"],
                "action": "removed_test_order",
                "reason": "is_test=True; retained in test-order audit output, not business analytics.",
                "original_city": row["city"],
                "canonical_city": canonical_city,
                "original_created_at": row["created_at"],
                "created_at_ist": created_at_ist,
                "timestamp_action": timestamp_action,
                "source_system": row["source_system"],
            })
            continue

        if row["status"] == "REFUNDED":
            refund = dict(working)
            refund["refund_order_id"] = row["order_id"]
            refund["original_order_id"] = row["order_id"][:-2] if row["order_id"].endswith("-R") else row["order_id"]
            refund["refund_link_status"] = "linked_suffix" if row["order_id"].endswith("-R") else "unlinked_no_suffix"
            refunds.append(refund)
            counts["refund_transactions"] += 1
            audit.append({
                "raw_row_number": raw_row_number,
                "order_id": row["order_id"],
                "action": "partition_refund",
                "reason": "REFUNDED status is retained as a separate negative refund transaction.",
                "original_city": row["city"],
                "canonical_city": canonical_city,
                "original_created_at": row["created_at"],
                "created_at_ist": created_at_ist,
                "timestamp_action": timestamp_action,
                "source_system": row["source_system"],
            })
            if row["order_id"].endswith("-R"):
                audit.append({
                    "raw_row_number": raw_row_number,
                    "order_id": row["order_id"],
                    "action": "refund_linked_suffix",
                    "reason": "The -R suffix identifies the base delivered order ID.",
                    "original_city": row["city"],
                    "canonical_city": canonical_city,
                    "original_created_at": row["created_at"],
                    "created_at_ist": created_at_ist,
                    "timestamp_action": timestamp_action,
                    "source_system": row["source_system"],
                })
        elif row["status"] == "DELIVERED":
            delivered.append(working)
            counts["delivered_orders"] += 1
            audit.append({
                "raw_row_number": raw_row_number,
                "order_id": row["order_id"],
                "action": "partition_delivered",
                "reason": "DELIVERED status is retained in the delivered-order fact.",
                "original_city": row["city"],
                "canonical_city": canonical_city,
                "original_created_at": row["created_at"],
                "created_at_ist": created_at_ist,
                "timestamp_action": timestamp_action,
                "source_system": row["source_system"],
            })
        elif row["status"] == "CANCELLED":
            cancelled.append(working)
            counts["cancelled_orders"] += 1
            audit.append({
                "raw_row_number": raw_row_number,
                "order_id": row["order_id"],
                "action": "partition_cancelled",
                "reason": "CANCELLED status is retained outside delivered and refund facts.",
                "original_city": row["city"],
                "canonical_city": canonical_city,
                "original_created_at": row["created_at"],
                "created_at_ist": created_at_ist,
                "timestamp_action": timestamp_action,
                "source_system": row["source_system"],
            })

        cleaned.append(working)

    counts["cleaned_non_test_rows"] = len(cleaned)
    counts["raw_rows"] = len(raw_orders)
    return cleaned, delivered, refunds, cancelled, test_rows, audit, counts
