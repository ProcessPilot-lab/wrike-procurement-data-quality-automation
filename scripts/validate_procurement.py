
import csv
import re
from collections import defaultdict
from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "data" / "procurement_requests.csv"
OUTPUT_FILE = BASE_DIR / "reports" / "procurement_exceptions.csv"

# Expected PO format: PO-2027-001
PO_PATTERN = re.compile(r"^PO-\d{4}-\d{3}$")

REQUIRED_COLUMNS = [
    "request_id",
    "po_number",
    "supplier",
    "amount",
    "currency",
    "request_date",
    "status",
]

records = []
exceptions = []


def add_exception(record, issue_type, severity, details):
    exceptions.append({
        "request_id": record.get("request_id", ""),
        "po_number": record.get("po_number", ""),
        "issue_type": issue_type,
        "severity": severity,
        "source_row": record.get("_row_number", ""),
        "details": details,
    })


# Check input file
if not INPUT_FILE.exists():
    raise FileNotFoundError(f"Input file not found: {INPUT_FILE}")


# Read procurement records
with INPUT_FILE.open("r", newline="", encoding="utf-8-sig") as file:
    reader = csv.DictReader(file)

    if reader.fieldnames is None:
        raise ValueError("The input CSV file is empty.")

    missing_columns = [
        column for column in REQUIRED_COLUMNS
        if column not in reader.fieldnames
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {', '.join(missing_columns)}"
        )

    for row_number, row in enumerate(reader, start=2):
        row["_row_number"] = row_number
        records.append(row)


# Group records for duplicate checks
po_groups = defaultdict(list)
request_id_groups = defaultdict(list)


# Validate individual records
for record in records:
    request_id = record["request_id"].strip().upper()
    po_number = record["po_number"].strip().upper()

    if not request_id:
        add_exception(
            record,
            "MISSING_REQUEST_ID",
            "High",
            "Request ID is missing."
        )
    else:
        request_id_groups[request_id].append(record)

    if not po_number:
        add_exception(
            record,
            "MISSING_PO_NUMBER",
            "High",
            "Purchase order number is missing."
        )
    elif not PO_PATTERN.fullmatch(po_number):
        add_exception(
            record,
            "INVALID_PO_FORMAT",
            "Medium",
            "PO number does not match expected format PO-YYYY-NNN."
        )
    else:
        po_groups[po_number].append(record)


# Detect duplicate purchase order numbers
for po_number, matching_records in po_groups.items():
    if len(matching_records) > 1:
        for record in matching_records:
            add_exception(
                record,
                "DUPLICATE_PO_NUMBER",
                "High",
                f"PO number {po_number} appears "
                f"{len(matching_records)} times."
            )


# Detect duplicate request IDs
for request_id, matching_records in request_id_groups.items():
    if len(matching_records) > 1:
        for record in matching_records:
            add_exception(
                record,
                "DUPLICATE_REQUEST_ID",
                "High",
                f"Request ID {request_id} appears "
                f"{len(matching_records)} times."
            )


# Create reports directory
OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

# Write exception report
fieldnames = [
    "request_id",
    "po_number",
    "issue_type",
    "severity",
    "source_row",
    "details",
]

with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(file, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(exceptions)


# Display validation results
print("\nPROCUREMENT DATA QUALITY VALIDATION")
print("-----------------------------------")
print(f"Total records analysed: {len(records)}")
print(f"Total exceptions identified: {len(exceptions)}")

print("\nEXCEPTION SUMMARY")
print("-----------------")

issue_counts = defaultdict(int)

for exception in exceptions:
    issue_counts[exception["issue_type"]] += 1

for issue_type, count in sorted(issue_counts.items()):
    print(f"{issue_type}: {count}")

print(f"\nException report saved to: {OUTPUT_FILE}")
