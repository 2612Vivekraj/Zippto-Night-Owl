from __future__ import annotations

import csv
import hashlib
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterable


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
ORDERS_PATH = RAW_DIR / "orders.csv"
CUSTOMERS_PATH = RAW_DIR / "customers.csv"
STORES_PATH = RAW_DIR / "stores.csv"
RIDERS_PATH = RAW_DIR / "riders.csv"
COST_HOUR_PATH = RAW_DIR / "cost_rider_by_hour.csv"
COST_SHEET_PATH = RAW_DIR / "cost_sheet.json"
REPORTS_DIR = PROJECT_ROOT / "reports"
REPORT_PATH = REPORTS_DIR / "data_quality_report.md"
SUMMARY_PATH = REPORTS_DIR / "data_quality_summary.csv"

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


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        return list(reader.fieldnames or []), list(reader)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def decimal_value(value: str) -> Decimal | None:
    if value is None or value.strip() == "":
        return None
    try:
        return Decimal(value.strip())
    except InvalidOperation:
        return None


def parse_timestamp(value: str) -> tuple[str, datetime | None]:
    if value is None or value.strip() == "":
        return "missing", None
    text = value.strip()
    if text.endswith("Z"):
        try:
            parsed = datetime.fromisoformat(text[:-1] + "+00:00")
            return "utc_z", parsed
        except ValueError:
            return "invalid", None
    try:
        parsed = datetime.fromisoformat(text)
        return "timezone_naive", parsed
    except ValueError:
        return "invalid", None


def md_table(headers: list[str], rows: Iterable[list[object]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(str(value).replace("|", "\\|") for value in row) + " |")
    return "\n".join(lines)


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    _, orders = read_csv(ORDERS_PATH)
    _, customers = read_csv(CUSTOMERS_PATH)
    _, stores = read_csv(STORES_PATH)
    _, riders = read_csv(RIDERS_PATH)
    _, hour_costs = read_csv(COST_HOUR_PATH)

    original_count = len(orders)
    issues: list[dict[str, object]] = []

    # Exact duplicate rows
    exact_counts = Counter(tuple(row.items()) for row in orders)
    exact_duplicate_extra_rows = sum(count - 1 for count in exact_counts.values() if count > 1)
    exact_duplicate_unique_rows = sum(1 for count in exact_counts.values() if count > 1)
    issues.append({
        "issue": "Exact duplicate rows",
        "scope": "orders.csv",
        "original_row_count": original_count,
        "affected_rows": exact_duplicate_extra_rows,
        "cleaning_decision": "Exclude extra occurrences from the analytics fact table; retain the first occurrence only after a row-level hash/deduplication review.",
        "reason": "The source contains no audit key to prove which duplicate occurrence is authoritative. First-occurrence retention prevents silent loss of distinct business records, but must be approved before an answer is calculated.",
        "rows_remaining_after_cleaning": original_count - exact_duplicate_extra_rows,
    })

    # Repeated order IDs and conflicts
    id_rows: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in orders:
        id_rows[row["order_id"]].append(row)
    repeated_id_groups = {key: rows for key, rows in id_rows.items() if len(rows) > 1}
    repeated_id_rows = sum(len(rows) for rows in repeated_id_groups.values())
    repeated_id_extra_rows = repeated_id_rows - len(repeated_id_groups)

    conflicting_groups = 0
    conflicting_rows = 0
    for rows in repeated_id_groups.values():
        distinct_records = {tuple(row.items()) for row in rows}
        if len(distinct_records) > 1:
            conflicting_groups += 1
            conflicting_rows += len(rows)
    issues.append({
        "issue": "Repeated order IDs",
        "scope": "orders.csv",
        "original_row_count": original_count,
        "affected_rows": repeated_id_extra_rows,
        "cleaning_decision": "Flag all repeated IDs. Only remove an exact duplicate copy; do not deduplicate conflicting records until an authoritative refund/original linkage rule is verified.",
        "reason": "Repeated IDs may represent legitimate refund suffixes or source duplication, while conflicting records could indicate data-integrity defects.",
        "rows_remaining_after_cleaning": original_count - exact_duplicate_extra_rows,
    })
    issues.append({
        "issue": "Conflicting repeated-ID records",
        "scope": "orders.csv",
        "original_row_count": original_count,
        "affected_rows": conflicting_rows,
        "cleaning_decision": "Quarantine conflicting groups for manual or rule-based reconciliation; do not silently drop or merge them.",
        "reason": f"{conflicting_groups} repeated-ID groups contain unequal full records.",
        "rows_remaining_after_cleaning": original_count - conflicting_rows,
    })

    # City spellings
    city_counts = Counter(row["city"] for row in orders)
    unmapped_cities = sorted(set(city_counts) - set(CITY_MAPPING))
    city_variant_rows = sum(count for value, count in city_counts.items() if value != CITY_MAPPING.get(value, value))
    issues.append({
        "issue": "Inconsistent city spellings",
        "scope": "orders.csv.city",
        "original_row_count": original_count,
        "affected_rows": city_variant_rows,
        "cleaning_decision": "Canonicalize observed variants using the evidence-based mapping; preserve raw city values and unmapped values.",
        "reason": f"Observed variants map to four canonical cities. Unmapped city labels: {', '.join(unmapped_cities) if unmapped_cities else 'none'}.",
        "rows_remaining_after_cleaning": original_count,
    })

    # Timestamp classifications
    timestamp_classes = Counter()
    timestamp_by_source = defaultdict(Counter)
    invalid_timestamp_rows: list[dict[str, str]] = []
    missing_timestamp_rows: list[dict[str, str]] = []
    for row in orders:
        classification, _ = parse_timestamp(row["created_at"])
        timestamp_classes[classification] += 1
        timestamp_by_source[row["source_system"]][classification] += 1
        if classification == "invalid":
            invalid_timestamp_rows.append(row)
        elif classification == "missing":
            missing_timestamp_rows.append(row)
    utc_rows = timestamp_classes["utc_z"]
    naive_rows = timestamp_classes["timezone_naive"]
    issues.append({
        "issue": "UTC versus IST timestamps",
        "scope": "orders.csv.created_at",
        "original_row_count": original_count,
        "affected_rows": utc_rows + naive_rows,
        "cleaning_decision": "For Z suffixed values, parse as UTC and retain the UTC value and a separate normalized UTC field. For timezone-naive values, do not guess UTC or IST; preserve them as timezone-naive pending source-confirmed timezone rules.",
        "reason": f"{utc_rows} rows explicitly end in Z; {naive_rows} rows are timezone-naive. Evidence differs by `source_system`.",
        "rows_remaining_after_cleaning": original_count - len(invalid_timestamp_rows) - len(missing_timestamp_rows),
    })
    issues.append({
        "issue": "Invalid timestamps",
        "scope": "orders.csv.created_at",
        "original_row_count": original_count,
        "affected_rows": len(invalid_timestamp_rows),
        "cleaning_decision": "Quarantine invalid timestamps from time-dependent analytics; do not convert or infer a timestamp.",
        "reason": "Invalid timestamps cannot be parsed by ISO timestamp evidence.",
        "rows_remaining_after_cleaning": original_count - len(invalid_timestamp_rows),
    })
    issues.append({
        "issue": "Missing timestamps",
        "scope": "orders.csv.created_at",
        "original_row_count": original_count,
        "affected_rows": len(missing_timestamp_rows),
        "cleaning_decision": "Exclude missing timestamps only from time-dependent calculations; retain their rows in non-temporal aggregates.",
        "reason": "A missing timestamp has no defensible launch or night/day classification.",
        "rows_remaining_after_cleaning": original_count - len(missing_timestamp_rows),
    })

    # Test orders
    test_rows = sum(row["is_test"].strip().lower() == "true" for row in orders)
    unknown_test_flags = sorted(set(row["is_test"] for row in orders) - {"True", "False"})
    issues.append({
        "issue": "Test orders",
        "scope": "orders.csv.is_test",
        "original_row_count": original_count,
        "affected_rows": test_rows,
        "cleaning_decision": "Quarantine test orders from business-answer calculations, retain in raw and quality reports.",
        "reason": f"`is_test=True` is explicit. Unknown test flags: {unknown_test_flags if unknown_test_flags else 'none'}.",
        "rows_remaining_after_cleaning": original_count - test_rows,
    })

    # Refund rows
    refunded_rows = sum(row["status"] == "REFUNDED" for row in orders)
    negative_refunds = 0
    nonnegative_refunds = 0
    for row in orders:
        if row["status"] == "REFUNDED":
            gmv = decimal_value(row["gmv"])
            if gmv is not None and gmv < 0:
                negative_refunds += 1
            else:
                nonnegative_refunds += 1
    issues.append({
        "issue": "Refund rows with negative GMV",
        "scope": "orders.csv.status/gmv",
        "original_row_count": original_count,
        "affected_rows": negative_refunds,
        "cleaning_decision": "Preserve negative refund GMV as refund records; never exclude them from net-GMV/refund calculations unless a separate delivered-only population is required.",
        "reason": f"{refunded_rows} REFUNDED rows were found; {negative_refunds} have negative GMV and {nonnegative_refunds} do not.",
        "rows_remaining_after_cleaning": original_count,
    })

    # Missing relationships
    customer_ids = {row["customer_id"] for row in customers}
    store_ids = {row["store_id"] for row in stores}
    rider_ids = {row["rider_id"] for row in riders}
    missing_customers = sorted(set(row["customer_id"] for row in orders) - customer_ids)
    missing_stores = sorted(set(row["store_id"] for row in orders) - store_ids)
    missing_riders = sorted(set(row["rider_id"] for row in orders) - rider_ids)
    missing_customer_rows = sum(row["customer_id"] in missing_customers for row in orders)
    missing_store_rows = sum(row["store_id"] in missing_stores for row in orders)
    missing_rider_rows = sum(row["rider_id"] in missing_riders for row in orders)
    relationship_affected = missing_customer_rows + missing_store_rows + missing_rider_rows
    issues.append({
        "issue": "Missing customer/store/rider relationships",
        "scope": "orders.csv IDs vs dimensions",
        "original_row_count": original_count,
        "affected_rows": relationship_affected,
        "cleaning_decision": "Leave records intact and report relationship orphans: customer, store, and rider separately. Exclude an order only from metrics requiring the missing relationship.",
        "reason": f"Missing customer references: {missing_customers or 'none'} ({missing_customer_rows} rows); missing stores: {missing_stores or 'none'} ({missing_store_rows} rows); missing riders: {missing_riders or 'none'} ({missing_rider_rows} rows).",
        "rows_remaining_after_cleaning": original_count - relationship_affected,
    })

    # Amount and duration validation
    numeric_issues: dict[str, int] = {}
    invalid_gmv = 0
    negative_gmv_delivered_or_cancelled = 0
    invalid_discount = 0
    negative_discount = 0
    invalid_delivery_fee = 0
    negative_delivery_fee = 0
    invalid_promised = 0
    invalid_delivered = 0
    negative_delivered = 0
    unreasonable_delivered = 0
    missing_delivered_by_status: Counter[str] = Counter()

    for row in orders:
        gmv = decimal_value(row["gmv"])
        discount = decimal_value(row["discount"])
        delivery_fee = decimal_value(row["delivery_fee"])
        promised = decimal_value(row["promised_minutes"])
        delivered = decimal_value(row["delivered_minutes"])

        if gmv is None:
            invalid_gmv += 1
        elif gmv < 0 and row["status"] != "REFUNDED":
            negative_gmv_delivered_or_cancelled += 1

        if discount is None:
            invalid_discount += 1
        elif discount < 0:
            negative_discount += 1
        if delivery_fee is None:
            invalid_delivery_fee += 1
        elif delivery_fee < 0:
            negative_delivery_fee += 1
        if promised is None or promised < 0:
            invalid_promised += 1
        if delivered is None:
            if row["status"] in {"CANCELLED", "REFUNDED"}:
                missing_delivered_by_status[row["status"]] += 1
        elif delivered < 0:
            negative_delivered += 1
        elif delivered > 10080:
            unreasonable_delivered += 1

    invalid_delivered = sum(row["delivered_minutes"] != "" and decimal_value(row["delivered_minutes"]) is None for row in orders)
    affected_amount_duration = (
        invalid_gmv + negative_gmv_delivered_or_cancelled + invalid_discount + negative_discount
        + invalid_delivery_fee + negative_delivery_fee + invalid_promised
        + invalid_delivered + negative_delivered + unreasonable_delivered
    )
    issues.append({
        "issue": "Invalid amounts and delivery durations",
        "scope": "orders.csv numeric fields",
        "original_row_count": original_count,
        "affected_rows": affected_amount_duration,
        "cleaning_decision": "Reject nonnumeric/negative invalid values from corresponding metric calculations, retain negative REFUNDED GMV, and preserve status-appropriate missing durations.",
        "reason": (
            f"gmv invalid={invalid_gmv}, negative GMV outside REFUNDED={negative_gmv_delivered_or_cancelled}; "
            f"discount invalid/negative={invalid_discount}/{negative_discount}; "
            f"delivery_fee invalid/negative={invalid_delivery_fee}/{negative_delivery_fee}; "
            f"promised invalid={invalid_promised}; delivered invalid/negative/>10080 minutes="
            f"{invalid_delivered}/{negative_delivered}/{unreasonable_delivered}; "
            f"missing delivered_minutes={missing_delivered_by_status['CANCELLED']} CANCELLED and "
            f"{missing_delivered_by_status['REFUNDED']} REFUNDED."
        ),
        "rows_remaining_after_cleaning": original_count - affected_amount_duration,
    })
    missing_delivered_count = sum(missing_delivered_by_status.values())
    issues.append({
        "issue": "Missing delivered durations",
        "scope": "orders.csv.delivered_minutes",
        "original_row_count": original_count,
        "affected_rows": missing_delivered_count,
        "cleaning_decision": "Preserve missing durations for CANCELLED and REFUNDED rows because status evidence explains them; exclude missing durations from delivered-time/on-time calculations.",
        "reason": f"Missing delivered_minutes is expected by status in {missing_delivered_by_status['CANCELLED']:,} CANCELLED rows and {missing_delivered_by_status['REFUNDED']:,} REFUNDED rows.",
        "rows_remaining_after_cleaning": original_count - missing_delivered_count,
    })

    # Verify source hashes and write reports
    source_paths = [
        ORDERS_PATH, CUSTOMERS_PATH, STORES_PATH, RIDERS_PATH,
        COST_HOUR_PATH, COST_SHEET_PATH,
        PROJECT_ROOT / "README.md", PROJECT_ROOT / "questions.md",
    ]
    hashes = {path.name: sha256(path) for path in source_paths if path.exists()}

    with SUMMARY_PATH.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "issue", "scope", "original_row_count", "affected_rows",
            "cleaning_decision", "reason", "rows_remaining_after_cleaning",
        ])
        writer.writeheader()
        writer.writerows(issues)

    lines = [
        "# Data Quality Report",
        "",
        "## Scope and safeguards",
        "",
        f"- Original order rows: **{original_count:,}**",
        "- Raw source files were read only and were not modified.",
        "- No UTC-to-IST conversion was inferred or applied.",
        "- Test orders and relationship orphans are quarantined for relevant calculations only.",
        "- Refund rows are retained as valid negative-GMV business records.",
        "",
        "## Issue summary",
        "",
    ]
    lines.append(md_table(
        ["Issue", "Original row count", "Affected rows", "Cleaning decision", "Reason", "Rows remaining after cleaning"],
        [
            [
                issue["issue"], issue["original_row_count"], issue["affected_rows"],
                issue["cleaning_decision"], issue["reason"], issue["rows_remaining_after_cleaning"],
            ]
            for issue in issues
        ],
    ))

    lines += [
        "",
        "## Repeated-ID detail",
        "",
        f"- Repeated-ID groups: **{len(repeated_id_groups):,}**",
        f"- Repeated-ID extra rows: **{repeated_id_extra_rows:,}**",
        f"- Conflicting repeated-ID groups: **{conflicting_groups:,}**",
        f"- Rows in conflicting repeated-ID groups: **{conflicting_rows:,}**",
        f"- Exact duplicate extra rows: **{exact_duplicate_extra_rows:,}**",
        f"- Exact duplicate row values: **{exact_duplicate_unique_rows:,}**",
        "",
        "## Timestamp evidence",
        "",
        f"- UTC `Z` suffix: **{utc_rows:,}**",
        f"- Timezone-naive: **{naive_rows:,}**",
        f"- Invalid: **{len(invalid_timestamp_rows):,}**",
        f"- Missing: **{len(missing_timestamp_rows):,}**",
        "",
        "Timestamp classification by `source_system`:",
        "",
    ]
    lines.append(md_table(
        ["source_system", "UTC Z", "Timezone naive", "Invalid", "Missing"],
        [
            [
                source,
                counts["utc_z"], counts["timezone_naive"],
                counts["invalid"], counts["missing"],
            ]
            for source, counts in sorted(timestamp_by_source.items())
        ],
    ))

    lines += [
        "",
        "## City evidence",
        "",
        md_table(
            ["Raw city", "Canonical city", "Rows"],
            [
                [value, CITY_MAPPING.get(value, "<unmapped>"), count]
                for value, count in sorted(city_counts.items())
            ],
        ),
        "",
        "## Relationship evidence",
        "",
        f"- Missing customer IDs: **{missing_customers or 'none'}** ({missing_customer_rows:,} rows)",
        f"- Missing store IDs: **{missing_stores or 'none'}** ({missing_store_rows:,} rows)",
        f"- Missing rider IDs: **{missing_riders or 'none'}** ({missing_rider_rows:,} rows)",
        "",
        "## Amount and duration evidence",
        "",
        f"- Invalid GMV values: **{invalid_gmv:,}**",
        f"- Negative GMV outside REFUNDED status: **{negative_gmv_delivered_or_cancelled:,}**",
        f"- Invalid discounts: **{invalid_discount:,}**",
        f"- Negative discounts: **{negative_discount:,}**",
        f"- Invalid delivery fees: **{invalid_delivery_fee:,}**",
        f"- Negative delivery fees: **{negative_delivery_fee:,}**",
        f"- Invalid promised durations: **{invalid_promised:,}**",
        f"- Invalid delivered durations: **{invalid_delivered:,}**",
        f"- Negative delivered durations: **{negative_delivered:,}**",
        f"- Delivered durations above 10,080 minutes: **{unreasonable_delivered:,}**",
        f"- Missing delivered durations: **{sum(missing_delivered_by_status.values()):,}**",
        f"- Missing durations by status: CANCELLED **{missing_delivered_by_status['CANCELLED']:,}**, REFUNDED **{missing_delivered_by_status['REFUNDED']:,}**",
        "",
        "## Source hashes",
        "",
        md_table(
            ["Source file", "SHA-256"],
            [[name, digest] for name, digest in sorted(hashes.items())],
        ),
        "",
    ]

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {REPORT_PATH}")
    print(f"Wrote {SUMMARY_PATH}")


if __name__ == "__main__":
    main()
