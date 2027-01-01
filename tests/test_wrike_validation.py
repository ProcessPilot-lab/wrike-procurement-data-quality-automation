
import sys
from pathlib import Path

# Make the scripts folder available for importing
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from validate_wrike_tasks import (  # type: ignore[import-not-found]
    extract_field,
    extract_procurement_data,
    validate_records
)


def create_record(request_id, po_number, supplier="Test Supplier"):
    """Create a sample procurement record for testing."""

    return {
        "wrike_task_id": "TEST-001",
        "task_title": "Test Procurement Request",
        "wrike_task_status": "Active",
        "request_id": request_id,
        "po_number": po_number,
        "supplier": supplier,
        "amount": "1000",
        "currency": "EUR",
        "request_date": "01 January 2027",
        "request_status": "Pending"
    }


def test_extract_field_returns_correct_value():
    description = (
        "**Procurement Request ID:** PR-1001\n"
        "**Purchase Order Number:** PO-2027-0001\n"
    )

    result = extract_field(description, "Purchase Order Number")

    assert result == "PO-2027-0001"


def test_extract_field_returns_empty_for_missing_po():
    description = (
        "**Procurement Request ID:** PR-1004\n"
        "**Purchase Order Number:**   \n"
        "**Supplier:** Global Supplies\n"
    )

    result = extract_field(description, "Purchase Order Number")

    assert result == ""


def test_extract_procurement_data():
    task = {
        "id": "TEST-001",
        "title": "PR-1001 - Test Supplier",
        "status": "Active",
        "description": (
            "**Procurement Request ID:** PR-1001\n"
            "**Purchase Order Number:** PO-2027-0001\n"
            "**Supplier:** Test Supplier\n"
            "**Amount:** 1000\n"
            "**Currency:** EUR\n"
            "**Request Date:** 01 January 2027\n"
            "**Request Status:** Approved\n"
        )
    }

    record = extract_procurement_data(task)

    assert record["request_id"] == "PR-1001"
    assert record["po_number"] == "PO-2027-0001"
    assert record["supplier"] == "Test Supplier"
    assert record["request_status"] == "Approved"
    assert record["wrike_task_status"] == "Active"


def test_duplicate_po_number_flags_both_records():
    records = [
        create_record("PR-1001", "PO-2027-0001"),
        create_record("PR-1002", "PO-2027-0001")
    ]

    exceptions = validate_records(records)

    duplicate_po = [
        item for item in exceptions
        if item["issue_type"] == "DUPLICATE_PO_NUMBER"
    ]

    assert len(duplicate_po) == 2


def test_duplicate_request_id_flags_both_records():
    records = [
        create_record("PR-1003", "PO-2027-0002"),
        create_record("PR-1003", "PO-2027-0003")
    ]

    exceptions = validate_records(records)

    duplicate_ids = [
        item for item in exceptions
        if item["issue_type"] == "DUPLICATE_REQUEST_ID"
    ]

    assert len(duplicate_ids) == 2


def test_missing_po_number_is_high_severity():
    records = [
        create_record("PR-1004", "")
    ]

    exceptions = validate_records(records)

    assert len(exceptions) == 1
    assert exceptions[0]["issue_type"] == "MISSING_PO_NUMBER"
    assert exceptions[0]["severity"] == "High"


def test_invalid_po_format_is_detected():
    records = [
        create_record("PR-1005", "INVALID-123")
    ]

    exceptions = validate_records(records)

    assert len(exceptions) == 1
    assert exceptions[0]["issue_type"] == "INVALID_PO_FORMAT"


def test_valid_record_has_no_exceptions():
    records = [
        create_record("PR-1006", "PO-2027-0006")
    ]

    exceptions = validate_records(records)

    assert exceptions == []


def test_wrike_dataset_produces_six_expected_exceptions():
    records = [
        create_record("PR-1001", "PO-2027-0001"),
        create_record("PR-1002", "PO-2027-0001"),
        create_record("PR-1003", "PO-2027-0002"),
        create_record("PR-1004", ""),
        create_record("PR-1005", "INVALID-123"),
        create_record("PR-1003", "PO-2027-0003")
    ]

    exceptions = validate_records(records)

    issue_counts = {}

    for exception in exceptions:
        issue = exception["issue_type"]
        issue_counts[issue] = issue_counts.get(issue, 0) + 1

    assert len(records) == 6
    assert len(exceptions) == 6

    assert issue_counts == {
        "DUPLICATE_PO_NUMBER": 2,
        "DUPLICATE_REQUEST_ID": 2,
        "MISSING_PO_NUMBER": 1,
        "INVALID_PO_FORMAT": 1
    }
