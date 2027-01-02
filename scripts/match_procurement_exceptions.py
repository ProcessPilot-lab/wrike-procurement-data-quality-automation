
import csv
import os
from collections import defaultdict
from pathlib import Path

from dotenv import load_dotenv

from scripts.wrike_client import fetch_tasks


# --------------------------------------------------
# 1. Configuration
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent

load_dotenv(ROOT / ".env")

EXCEPTION_FOLDER_ID = os.getenv("EXCEPTION_FOLDER_ID")

REPORT_FILE = ROOT / "reports" / "wrike_procurement_exceptions.csv"

# Wrike custom field ID for Exception Key
EXCEPTION_KEY_FIELD_ID = "IEAG44OAJUAN4JC2"

ISSUE_KEY_PREFIXES = {
    "DUPLICATE_PO_NUMBER": "DUPLICATE_PO",
    "DUPLICATE_REQUEST_ID": "DUPLICATE_REQUEST_ID",
    "MISSING_PO_NUMBER": "MISSING_PO",
    "INVALID_PO_FORMAT": "INVALID_PO_FORMAT",
}


# --------------------------------------------------
# 2. Validate configuration
# --------------------------------------------------

def validate_configuration():

    if not EXCEPTION_FOLDER_ID:
        raise ValueError(
            "EXCEPTION_FOLDER_ID is missing from .env"
        )

    if not REPORT_FILE.exists():
        raise FileNotFoundError(
            f"Exception report not found: {REPORT_FILE}"
        )


# --------------------------------------------------
# 3. Generate stable keys from Python findings
# --------------------------------------------------

def generate_exception_key(record):

    issue_type = record.get("issue_type", "").strip()
    prefix = ISSUE_KEY_PREFIXES.get(issue_type)

    if not prefix:
        return None

    if issue_type == "DUPLICATE_PO_NUMBER":
        reference = record.get("po_number", "").strip()
    else:
        reference = record.get("request_id", "").strip()

    if not reference:
        return None

    return f"{prefix}:{reference}"


def load_python_findings():

    findings = defaultdict(list)

    with REPORT_FILE.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        for record in reader:

            exception_key = generate_exception_key(record)

            if exception_key:
                findings[exception_key].append(record)

    return findings


# --------------------------------------------------
# 4. Extract Exception Keys from Wrike
# --------------------------------------------------

def extract_wrike_exception_key(task):

    custom_fields = task.get("customFields", [])

    for field in custom_fields:

        if field.get("id") == EXCEPTION_KEY_FIELD_ID:

            value = field.get("value")

            if value:
                return str(value).strip()

    return None


# --------------------------------------------------
# 5. Match Python findings with Wrike tasks
# --------------------------------------------------

def match_exceptions(python_findings, wrike_tasks):

    wrike_by_key = defaultdict(list)
    unkeyed_tasks = []

    for task in wrike_tasks:

        exception_key = extract_wrike_exception_key(task)

        if exception_key:
            wrike_by_key[exception_key].append(task)
        else:
            unkeyed_tasks.append(task)

    print("\nEXCEPTION MATCHING RESULTS")
    print("==========================")

    print(
        "Python findings:",
        sum(len(rows) for rows in python_findings.values())
    )

    print(
        "Unique Python exception keys:",
        len(python_findings)
    )

    print(
        "Wrike exception tasks:",
        len(wrike_tasks)
    )

    matched = 0
    missing = 0
    duplicates = 0

    for exception_key, records in sorted(python_findings.items()):

        matching_tasks = wrike_by_key.get(exception_key, [])

        print(f"\nException Key: {exception_key}")
        print("Python finding rows:", len(records))

        if len(matching_tasks) == 1:

            matched += 1

            task = matching_tasks[0]

            print("MATCH: SUCCESS")
            print("Wrike task:", task.get("title"))
            print("Wrike task ID:", task.get("id"))

        elif len(matching_tasks) == 0:

            missing += 1
            print("MATCH: NOT FOUND")

        else:

            duplicates += 1
            print("MATCH: DUPLICATE WRike KEYS")

            for task in matching_tasks:
                print("Duplicate task:", task.get("title"))
                print("Task ID:", task.get("id"))

    # Identify keyed Wrike tasks without a Python finding
    unexpected = []

    for exception_key, tasks in wrike_by_key.items():

        if exception_key not in python_findings:
            unexpected.extend(tasks)

    print("\nSUMMARY")
    print("=======")
    print("Matched exception keys:", matched)
    print("Missing exception keys:", missing)
    print("Duplicate Wrike keys:", duplicates)
    print("Unexpected keyed Wrike tasks:", len(unexpected))
    print("Tasks without Exception Key:", len(unkeyed_tasks))

    for task in unkeyed_tasks:
        print("Unkeyed task:", task.get("title"))

    return {
        "matched": matched,
        "missing": missing,
        "duplicates": duplicates,
        "unexpected": len(unexpected),
        "unkeyed": len(unkeyed_tasks),
    }


# --------------------------------------------------
# 6. Execute read-only matching
# --------------------------------------------------

def main():

    validate_configuration()

    print("\nFETCHING PYTHON EXCEPTION FINDINGS...")

    python_findings = load_python_findings()

    print("Python exception keys generated:", len(python_findings))

    print("\nFETCHING WRIKE EXCEPTION TASKS...")

    wrike_tasks = fetch_tasks(EXCEPTION_FOLDER_ID)

    print("Wrike tasks retrieved:", len(wrike_tasks))

    match_exceptions(python_findings, wrike_tasks)


if __name__ == "__main__":
    main()
