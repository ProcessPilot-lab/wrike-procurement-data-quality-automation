
import csv
import subprocess
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent.parent
SCRIPT = PROJECT_DIR / "scripts" / "validate_procurement.py"
DATA_FILE = PROJECT_DIR / "data" / "procurement_requests.csv"
REPORT_FILE = PROJECT_DIR / "reports" / "procurement_exceptions.csv"


def test_validation_script_runs():
    result = subprocess.run(
        [sys.executable, str(SCRIPT)],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0, result.stderr
    assert "Total records analysed: 9" in result.stdout
    assert "Total exceptions identified: 6" in result.stdout


def test_exception_report_exists():
    assert REPORT_FILE.exists()


def test_exception_report_has_expected_issues():
    with REPORT_FILE.open(
        "r",
        newline="",
        encoding="utf-8"
    ) as file:
        rows = list(csv.DictReader(file))

    issue_types = [row["issue_type"] for row in rows]

    assert len(rows) == 6
    assert issue_types.count("DUPLICATE_PO_NUMBER") == 2
    assert issue_types.count("MISSING_PO_NUMBER") == 1
    assert issue_types.count("INVALID_PO_FORMAT") == 1
    assert issue_types.count("DUPLICATE_REQUEST_ID") == 2


def test_duplicate_po_records_are_both_flagged():
    with REPORT_FILE.open(
        "r",
        newline="",
        encoding="utf-8"
    ) as file:
        rows = list(csv.DictReader(file))

    duplicate_rows = [
        row for row in rows
        if row["issue_type"] == "DUPLICATE_PO_NUMBER"
    ]

    assert {row["request_id"] for row in duplicate_rows} == {
        "PR-1001",
        "PR-1002"
    }
