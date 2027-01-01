
import os
import re
import csv
from pathlib import Path
from collections import Counter

from dotenv import load_dotenv

from execution_logger import log_execution
from wrike_client import fetch_tasks


# --------------------------------------------------
# 1. Load configuration
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent

load_dotenv(ROOT / ".env")

FOLDER_ID = os.getenv("FOLDER_ID")

OUTPUT_FILE = ROOT / "reports" / "wrike_procurement_exceptions.csv"

PO_PATTERN = re.compile(r"^PO-\d{4}-\d{4}$")


# --------------------------------------------------
# 2. Retrieve tasks from Wrike
# --------------------------------------------------

def fetch_wrike_tasks():

    if not FOLDER_ID:
        raise ValueError(
            "Missing FOLDER_ID in the project .env file."
        )

    return fetch_tasks(FOLDER_ID)


# --------------------------------------------------
# 3. Extract fields from task descriptions
# --------------------------------------------------

def extract_field(description, field_name):

    if not isinstance(description, str) or not description:
        return ""

    pattern = (
        rf"(?m)^\s*(?:\*\*)?"
        rf"{re.escape(field_name)}:"
        rf"(?:\*\*)?[ \t]*(.*)$"
    )

    match = re.search(pattern, description)

    return match.group(1).strip() if match else ""


# --------------------------------------------------
# 4. Extract procurement data
# --------------------------------------------------

def extract_procurement_data(task):

    description = task.get("description", "")

    return {
        "wrike_task_id": task.get("id", ""),
        "task_title": task.get("title", ""),
        "wrike_task_status": task.get("status", ""),

        "request_id": extract_field(
            description,
            "Procurement Request ID"
        ),

        "po_number": extract_field(
            description,
            "Purchase Order Number"
        ),

        "supplier": extract_field(
            description,
            "Supplier"
        ),

        "amount": extract_field(
            description,
            "Amount"
        ),

        "currency": extract_field(
            description,
            "Currency"
        ),

        "request_date": extract_field(
            description,
            "Request Date"
        ),

        "request_status": extract_field(
            description,
            "Request Status"
        )
    }


# --------------------------------------------------
# 5. Validate procurement records
# --------------------------------------------------

def validate_records(records):

    exceptions = []

    po_counts = Counter(
        record["po_number"]
        for record in records
        if record["po_number"]
    )

    request_counts = Counter(
        record["request_id"]
        for record in records
        if record["request_id"]
    )

    for record in records:

        request_id = record["request_id"]
        po_number = record["po_number"]

        # Missing procurement request ID
        if not request_id:

            exceptions.append({
                **record,
                "issue_type": "MISSING_REQUEST_ID",
                "severity": "High",
                "details": "Procurement Request ID is missing."
            })

        # Duplicate procurement request ID
        elif request_counts[request_id] > 1:

            exceptions.append({
                **record,
                "issue_type": "DUPLICATE_REQUEST_ID",
                "severity": "High",
                "details": (
                    f"Procurement Request ID {request_id} "
                    "appears more than once."
                )
            })

        # Missing purchase order number
        if not po_number:

            exceptions.append({
                **record,
                "issue_type": "MISSING_PO_NUMBER",
                "severity": "High",
                "details": "Purchase Order Number is missing."
            })

        else:

            # Invalid purchase order format
            if not PO_PATTERN.fullmatch(po_number):

                exceptions.append({
                    **record,
                    "issue_type": "INVALID_PO_FORMAT",
                    "severity": "Medium",
                    "details": (
                        f"Purchase Order Number {po_number} "
                        "does not match the expected format "
                        "PO-YYYY-NNNN."
                    )
                })

            # Duplicate purchase order number
            if po_counts[po_number] > 1:

                exceptions.append({
                    **record,
                    "issue_type": "DUPLICATE_PO_NUMBER",
                    "severity": "High",
                    "details": (
                        f"Purchase Order Number {po_number} "
                        "appears more than once."
                    )
                })

    return exceptions


# --------------------------------------------------
# 6. Save procurement exception report
# --------------------------------------------------

def save_exception_report(exceptions):

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    fieldnames = [
        "wrike_task_id",
        "task_title",
        "request_id",
        "po_number",
        "supplier",
        "amount",
        "currency",
        "request_date",
        "request_status",
        "wrike_task_status",
        "issue_type",
        "severity",
        "details"
    ]

    with open(
        OUTPUT_FILE,
        mode="w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(exceptions)


# --------------------------------------------------
# 7. Execute procurement validation
# --------------------------------------------------

def main():

    try:

        print("\nStarting Wrike procurement validation...")

        # Retrieve tasks through the reusable client
        tasks = fetch_wrike_tasks()

        print("Total Wrike tasks retrieved:", len(tasks))

        # Extract procurement information
        records = [
            extract_procurement_data(task)
            for task in tasks
        ]

        # Validate procurement records
        exceptions = validate_records(records)

        print("\nPROCUREMENT VALIDATION SUMMARY")
        print("==============================")

        print("Records checked:", len(records))
        print("Exceptions found:", len(exceptions))

        if exceptions:

            issue_counts = Counter(
                exception["issue_type"]
                for exception in exceptions
            )

            print("\nException breakdown:")

            for issue_type, count in issue_counts.items():

                print(f"{issue_type}: {count}")

        else:

            print("\nNo procurement exceptions found.")

        # Save exception report
        save_exception_report(exceptions)

        print("\nException report saved to:")
        print(OUTPUT_FILE)

        # Log successful execution
        log_execution(
            records_checked=len(records),
            exceptions_found=len(exceptions),
            status="SUCCESS"
        )

        print("\nValidation completed successfully.")

    except Exception as error:

        # Log failed execution
        log_execution(
            records_checked=0,
            exceptions_found=0,
            status="FAILED"
        )

        print("\nProcurement validation failed:")
        print(error)

        raise


# --------------------------------------------------
# 8. Run script
# --------------------------------------------------

if __name__ == "__main__":
    main()
