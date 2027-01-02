from scripts.match_procurement_exceptions import (
    generate_exception_key,
    extract_wrike_exception_key,
    match_exceptions,
)


def test_duplicate_po_key():
    record = {
        "issue_type": "DUPLICATE_PO_NUMBER",
        "po_number": "PO-2027-0001",
    }

    assert generate_exception_key(record) == (
        "DUPLICATE_PO:PO-2027-0001"
    )


def test_duplicate_request_id_key():
    record = {
        "issue_type": "DUPLICATE_REQUEST_ID",
        "request_id": "PR-1003",
    }

    assert generate_exception_key(record) == (
        "DUPLICATE_REQUEST_ID:PR-1003"
    )


def test_missing_po_key():
    record = {
        "issue_type": "MISSING_PO_NUMBER",
        "request_id": "PR-1004",
    }

    assert generate_exception_key(record) == "MISSING_PO:PR-1004"


def test_invalid_po_format_key():
    record = {
        "issue_type": "INVALID_PO_FORMAT",
        "request_id": "PR-1005",
    }

    assert generate_exception_key(record) == (
        "INVALID_PO_FORMAT:PR-1005"
    )


def test_unknown_issue_type_returns_none():
    record = {
        "issue_type": "UNKNOWN",
        "request_id": "PR-1006",
    }

    assert generate_exception_key(record) is None


def test_missing_reference_returns_none():
    record = {
        "issue_type": "MISSING_PO_NUMBER",
        "request_id": "",
    }

    assert generate_exception_key(record) is None


def test_extract_wrike_exception_key():
    task = {
        "customFields": [
            {
                "id": "IEAG44OAJUAN4JC2",
                "value": "DUPLICATE_PO:PO-2027-0001",
            }
        ]
    }

    assert extract_wrike_exception_key(task) == (
        "DUPLICATE_PO:PO-2027-0001"
    )


def test_extract_missing_wrike_exception_key():
    task = {"customFields": []}

    assert extract_wrike_exception_key(task) is None


def test_successful_matching(capsys):
    python_findings = {
        "DUPLICATE_PO:PO-2027-0001": [{"request_id": "PR-1001"}]
    }

    wrike_tasks = [
        {
            "id": "TASK-001",
            "title": "EXC-001 - Duplicate Purchase Order Number",
            "customFields": [
                {
                    "id": "IEAG44OAJUAN4JC2",
                    "value": "DUPLICATE_PO:PO-2027-0001",
                }
            ],
        }
    ]

    result = match_exceptions(python_findings, wrike_tasks)

    assert result["matched"] == 1
    assert result["missing"] == 0
    assert result["duplicates"] == 0
    assert result["unexpected"] == 0
    assert result["unkeyed"] == 0


def test_missing_wrike_task(capsys):
    python_findings = {
        "MISSING_PO:PR-1004": [{"request_id": "PR-1004"}]
    }

    result = match_exceptions(python_findings, [])

    assert result["matched"] == 0
    assert result["missing"] == 1


def test_duplicate_wrike_keys(capsys):
    python_findings = {
        "DUPLICATE_PO:PO-2027-0001": [{"request_id": "PR-1001"}]
    }

    wrike_tasks = [
        {
            "id": "TASK-001",
            "title": "Exception task 1",
            "customFields": [
                {
                    "id": "IEAG44OAJUAN4JC2",
                    "value": "DUPLICATE_PO:PO-2027-0001",
                }
            ],
        },
        {
            "id": "TASK-002",
            "title": "Exception task 2",
            "customFields": [
                {
                    "id": "IEAG44OAJUAN4JC2",
                    "value": "DUPLICATE_PO:PO-2027-0001",
                }
            ],
        },
    ]

    result = match_exceptions(python_findings, wrike_tasks)

    assert result["duplicates"] == 1
    assert result["matched"] == 0


def test_unexpected_wrike_key(capsys):
    python_findings = {}

    wrike_tasks = [
        {
            "id": "TASK-003",
            "title": "Unexpected exception",
            "customFields": [
                {
                    "id": "IEAG44OAJUAN4JC2",
                    "value": "UNEXPECTED:KEY",
                }
            ],
        }
    ]

    result = match_exceptions(python_findings, wrike_tasks)

    assert result["unexpected"] == 1


def test_unkeyed_wrike_task(capsys):
    python_findings = {}

    wrike_tasks = [
        {
            "id": "TASK-004",
            "title": "TEST-EXC-005 - Resolution Control Testing",
            "customFields": [],
        }
    ]

    result = match_exceptions(python_findings, wrike_tasks)

    assert result["unkeyed"] == 1