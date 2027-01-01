
import os
import re
import csv
import sys
from pathlib import Path
from collections import Counter

import requests
from dotenv import load_dotenv
from execution_logger import log_execution

# --------------------------------------------------
# 1. Load configuration
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

ACCESS_TOKEN = os.getenv("WRIKE_ACCESS_TOKEN")
API_HOST = os.getenv("WRIKE_API_HOST")
FOLDER_ID = os.getenv("FOLDER_ID")

OUTPUT_FILE = ROOT / "reports" / "wrike_procurement_exceptions.csv"

if not all([ACCESS_TOKEN, API_HOST, FOLDER_ID]):
    sys.exit("ERROR: Missing Wrike configuration in .env")

# Expected format: PO-2027-0001
PO_PATTERN = re.compile(r"^PO-\d{4}-\d{4}$")


# --------------------------------------------------
# 2. Retrieve tasks from Wrike
# --------------------------------------------------

def fetch_wrike_tasks():

    url = f"https://{API_HOST}/api/v4/folders/{FOLDER_ID}/tasks"

    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Accept": "application/json"
    }

    params = {
        "fields": '["description"]',
        "descriptionFormat": "Markdown",
        "pageSize": 1000
    }

    all_tasks = []
    next_page_token = None

    try:
        with requests.Session() as session:

            while True:

                if next_page_token:
                    params["nextPageToken"] = next_page_token
                else:
                    params.pop("nextPageToken", None)

                response = session.get(
                    url,
                    headers=headers,
                    params=params,
                    timeout=30
                )

                print("Wrike API HTTP status:", response.status_code)

                if response.status_code != 200:
                    raise RuntimeError(
                        f"Wrike API error: {response.text}"
                    )

                result = response.json()

                if not isinstance(result, dict):
                    raise RuntimeError("Unexpected Wrike response.")

                tasks = result.get("data")

                if not isinstance(tasks, list):
                    raise RuntimeError("Invalid task data returned by Wrike.")

                all_tasks.extend(tasks)

                next_page_token = result.get("nextPageToken")

                if not next_page_token:
                    break

    except requests.RequestException as error:
        raise RuntimeError(
            f"Wrike connection failed: {error}"
        ) from error

    return all_tasks


# --------------------------------------------------
# 3. Extract procurement fields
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


def extract_procurement_data(task):

    description = task.get("description", "")

    return {
        "wrike_task_id": task.get("id", ""),
        "task_title": task.get("title", ""),
        "wrike_task_status": task.get("status", ""),
        "request_id": extract_field(
            description, "Procurement Request ID"
        ),
        "po_number": extract_field(
            description, "Purchase Order Number"
        ),
        "supplier": extract_field(
            description, "Supplier"
        ),
        "amount": extract_field(
            description, "Amount"
        ),
        "currency": extract_field(
            description, "Currency"
        ),
        "request_date": extract_field(
            description, "Request Date"
        ),
        "request_status": extract_field(
            description, "Request Status"
        )
    }


# --------------------------------------------------
# 4. Validate procurement records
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

        if not request_id:
            exceptions.append({
                **record,
                "issue_type": "MISSING_REQUEST_ID",
                "severity": "High",
                "details": "Procurement request ID is missing."
            })

        elif request_counts[request_id] > 1:
            exceptions.append({
                **record,
                "issue_type": "DUPLICATE_REQUEST_ID",
                "severity": "High",
                "details": (
                    f"Request ID {request_id} appears "
                    f"{request_counts[request_id]} times."
                )
            })

        if not po_number:
            exceptions.append({
                **record,
                "issue_type": "MISSING_PO_NUMBER",
                "severity": "High",
                "details": "Purchase order number is missing."
            })

        elif not PO_PATTERN.fullmatch(po_number):
            exceptions.append({
                **record,
                "issue_type": "INVALID_PO_FORMAT",
                "severity": "Medium",
                "details": (
                    "PO number must follow PO-YYYY-NNNN format."
                )
            })

        if po_number and po_counts[po_number] > 1:
            exceptions.append({
                **record,
                "issue_type": "DUPLICATE_PO_NUMBER",
                "severity": "High",
                "details": (
                    f"PO number {po_number} appears "
                    f"{po_counts[po_number]} times."
                )
            })

    return exceptions


# --------------------------------------------------
# 5. Generate exception report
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

    with OUTPUT_FILE.open(
        "w",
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
# 6. Run validation and record execution
# --------------------------------------------------

def main():

    records_checked = 0

    print("\nWRIKE PROCUREMENT DATA VALIDATION")
    print("=================================")

    try:

        tasks = fetch_wrike_tasks()

        records = [
            extract_procurement_data(task)
            for task in tasks
        ]

        records_checked = len(records)

        exceptions = validate_records(records)

        print("\nVALIDATION SUMMARY")
        print("------------------")
        print("Total Wrike tasks analysed:", len(records))
        print("Total exceptions identified:", len(exceptions))

        print("\nEXCEPTION BREAKDOWN")
        print("-------------------")

        issue_counts = Counter(
            exception["issue_type"]
            for exception in exceptions
        )

        for issue, count in sorted(issue_counts.items()):
            print(f"{issue}: {count}")

        save_exception_report(exceptions)

        log_execution(
            records_checked=records_checked,
            exceptions_found=len(exceptions),
            status="SUCCESS"
        )

        print("\nException report saved to:")
        print(OUTPUT_FILE)

        print("\nExecution log updated.")
        print("\nValidation completed.")

    except Exception as error:

        try:
            log_execution(
                records_checked=records_checked,
                exceptions_found=0,
                status="FAILED"
            )
        except Exception as logging_error:
            print("Execution logging also failed:", logging_error)

        print("\nVALIDATION FAILED:", error)
        raise


if __name__ == "__main__":
    main()
