
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import validate_wrike_tasks as wrike_validation


def create_record(request_id, po_number, supplier="Test Supplier"):
    """Create a sample procurement record for testing."""
    return {
        "wrike_task_id": "TASK-001",
        "task_title": "Test Procurement Request",
        "request_id": request_id,
        "po_number": po_number,
        "supplier": supplier,
        "amount": "1000",
        "currency": "EUR",
        "request_date": "2027-01-01",
        "request_status": "Approved",
        "wrike_task_status": "Active",
    }


# --------------------------------------------------
# 1. Test field extraction
# --------------------------------------------------

def test_extract_field_returns_correct_value():
    description = "**Purchase Order Number:** PO-2027-0001"

    result = wrike_validation.extract_field(
        description, "Purchase Order Number"
    )

    assert result == "PO-2027-0001"


def test_extract_field_supports_plain_text():
    description = "Purchase Order Number: PO-2027-0001"

    result = wrike_validation.extract_field(
        description, "Purchase Order Number"
    )

    assert result == "PO-2027-0001"


def test_extract_field_returns_empty_for_missing_po():
    description = "Supplier: Test Supplier"

    result = wrike_validation.extract_field(
        description, "Purchase Order Number"
    )

    assert result == ""


def test_extract_field_handles_empty_description():
    assert wrike_validation.extract_field(
        "", "Purchase Order Number"
    ) == ""


def test_extract_field_handles_none_description():
    assert wrike_validation.extract_field(
        None, "Purchase Order Number"
    ) == ""


# --------------------------------------------------
# 2. Test procurement data extraction
# --------------------------------------------------

def test_extract_procurement_data():
    task = {
        "id": "TASK-001",
        "title": "PR-1001",
        "status": "Active",
        "description": (
            "**Procurement Request ID:** PR-1001\n"
            "**Purchase Order Number:** PO-2027-0001\n"
            "**Supplier:** EuroTech Ltd\n"
            "**Amount:** 7800\n"
            "**Currency:** EUR\n"
            "**Request Date:** 2027-01-01\n"
            "**Request Status:** Approved"
        ),
    }

    result = wrike_validation.extract_procurement_data(task)

    assert result["request_id"] == "PR-1001"
    assert result["po_number"] == "PO-2027-0001"
    assert result["supplier"] == "EuroTech Ltd"
    assert result["amount"] == "7800"
    assert result["currency"] == "EUR"
    assert result["request_date"] == "2027-01-01"
    assert result["request_status"] == "Approved"
    assert result["wrike_task_status"] == "Active"


# --------------------------------------------------
# 3. Test procurement validation
# --------------------------------------------------

def test_duplicate_po_number_flags_both_records():
    records = [
        create_record("PR-1001", "PO-2027-0001"),
        create_record("PR-1002", "PO-2027-0001"),
    ]

    exceptions = wrike_validation.validate_records(records)

    duplicate_exceptions = [
        item for item in exceptions
        if item["issue_type"] == "DUPLICATE_PO_NUMBER"
    ]

    assert len(duplicate_exceptions) == 2


def test_duplicate_request_id_flags_both_records():
    records = [
        create_record("PR-1001", "PO-2027-0001"),
        create_record("PR-1001", "PO-2027-0002"),
    ]

    exceptions = wrike_validation.validate_records(records)

    duplicate_exceptions = [
        item for item in exceptions
        if item["issue_type"] == "DUPLICATE_REQUEST_ID"
    ]

    assert len(duplicate_exceptions) == 2


def test_missing_po_number_is_high_severity():
    records = [
        create_record("PR-1001", ""),
    ]

    exceptions = wrike_validation.validate_records(records)

    assert any(
        item["issue_type"] == "MISSING_PO_NUMBER"
        and item["severity"] == "High"
        for item in exceptions
    )


def test_invalid_po_format_is_detected():
    records = [
        create_record("PR-1001", "INVALID-123"),
    ]

    exceptions = wrike_validation.validate_records(records)

    assert any(
        item["issue_type"] == "INVALID_PO_FORMAT"
        for item in exceptions
    )


def test_valid_record_has_no_exceptions():
    records = [
        create_record("PR-1001", "PO-2027-0001"),
    ]

    exceptions = wrike_validation.validate_records(records)

    assert exceptions == []


def test_wrike_dataset_produces_six_expected_exceptions():
    records = [
        create_record("PR-1001", "PO-2027-0001"),
        create_record("PR-1002", "PO-2027-0001"),
        create_record("PR-1003", "PO-2027-0002"),
        create_record("PR-1004", ""),
        create_record("PR-1005", "INVALID-123"),
        create_record("PR-1003", "PO-2027-0003"),
    ]

    exceptions = wrike_validation.validate_records(records)

    assert len(exceptions) == 6


# --------------------------------------------------
# 4. Test exception report generation
# --------------------------------------------------

def test_save_exception_report_creates_csv(monkeypatch, tmp_path):
    report_path = tmp_path / "exceptions.csv"

    monkeypatch.setattr(
        wrike_validation,
        "OUTPUT_FILE",
        report_path,
    )

    exceptions = [
        {
            **create_record("PR-1001", ""),
            "issue_type": "MISSING_PO_NUMBER",
            "severity": "High",
            "details": "Purchase order number is missing.",
        }
    ]

    wrike_validation.save_exception_report(exceptions)

    assert report_path.exists()

    content = report_path.read_text(encoding="utf-8-sig")

    assert "request_id" in content
    assert "po_number" in content
    assert "issue_type" in content
    assert "severity" in content
    assert "PR-1001" in content
    assert "MISSING_PO_NUMBER" in content
