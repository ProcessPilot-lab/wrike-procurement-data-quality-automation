
import sys
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import requests

# Make scripts folder available for imports
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import wrike_client


# --------------------------------------------------
# 1. Test configuration validation
# --------------------------------------------------

def test_validate_configuration_success():

    with patch.object(
        wrike_client,
        "ACCESS_TOKEN",
        "test_access_token"
    ), patch.object(
        wrike_client,
        "API_HOST",
        "www.wrike.com"
    ):

        wrike_client.validate_configuration()


def test_validate_configuration_missing_token():

    with patch.object(
        wrike_client,
        "ACCESS_TOKEN",
        None
    ), patch.object(
        wrike_client,
        "API_HOST",
        "www.wrike.com"
    ):

        with pytest.raises(
            ValueError,
            match="WRIKE_ACCESS_TOKEN"
        ):

            wrike_client.validate_configuration()


def test_validate_configuration_missing_api_host():

    with patch.object(
        wrike_client,
        "ACCESS_TOKEN",
        "test_access_token"
    ), patch.object(
        wrike_client,
        "API_HOST",
        None
    ):

        with pytest.raises(
            ValueError,
            match="WRIKE_API_HOST"
        ):

            wrike_client.validate_configuration()


# --------------------------------------------------
# 2. Test folder ID validation
# --------------------------------------------------

def test_fetch_tasks_requires_folder_id():

    with patch.object(
        wrike_client,
        "ACCESS_TOKEN",
        "test_access_token"
    ), patch.object(
        wrike_client,
        "API_HOST",
        "www.wrike.com"
    ):

        with pytest.raises(
            ValueError,
            match="folder ID is required"
        ):

            wrike_client.fetch_tasks("")


# --------------------------------------------------
# 3. Test successful task retrieval
# --------------------------------------------------

@patch("wrike_client.requests.Session")
def test_fetch_tasks_returns_records(mock_session):

    mock_response = Mock()

    mock_response.status_code = 200

    mock_response.json.return_value = {
        "data": [
            {
                "id": "TASK-001",
                "title": "Procurement Request 001",
                "status": "Active"
            },
            {
                "id": "TASK-002",
                "title": "Procurement Request 002",
                "status": "Active"
            }
        ]
    }

    mock_session.return_value.__enter__.return_value.get.return_value = (
        mock_response
    )

    with patch.object(
        wrike_client,
        "ACCESS_TOKEN",
        "test_access_token"
    ), patch.object(
        wrike_client,
        "API_HOST",
        "www.wrike.com"
    ):

        tasks = wrike_client.fetch_tasks("TEST-FOLDER")

    assert len(tasks) == 2
    assert tasks[0]["id"] == "TASK-001"
    assert tasks[1]["id"] == "TASK-002"


# --------------------------------------------------
# 4. Test pagination
# --------------------------------------------------

@patch("wrike_client.requests.Session")
def test_fetch_tasks_handles_pagination(mock_session):

    first_response = Mock()

    first_response.status_code = 200

    first_response.json.return_value = {
        "data": [
            {"id": "TASK-001"}
        ],
        "nextPageToken": "NEXT-PAGE"
    }

    second_response = Mock()

    second_response.status_code = 200

    second_response.json.return_value = {
        "data": [
            {"id": "TASK-002"}
        ]
    }

    mock_session.return_value.__enter__.return_value.get.side_effect = [
        first_response,
        second_response
    ]

    with patch.object(
        wrike_client,
        "ACCESS_TOKEN",
        "test_access_token"
    ), patch.object(
        wrike_client,
        "API_HOST",
        "www.wrike.com"
    ):

        tasks = wrike_client.fetch_tasks("TEST-FOLDER")

    assert len(tasks) == 2

    assert [task["id"] for task in tasks] == [
        "TASK-001",
        "TASK-002"
    ]

    assert mock_session.return_value.__enter__.return_value.get.call_count == 2


# --------------------------------------------------
# 5. Test API error handling
# --------------------------------------------------

@patch("wrike_client.requests.Session")
def test_fetch_tasks_handles_http_error(mock_session):

    mock_response = Mock()

    mock_response.status_code = 401

    mock_response.raise_for_status.side_effect = (
        requests.HTTPError("Unauthorized")
    )

    mock_session.return_value.__enter__.return_value.get.return_value = (
        mock_response
    )

    with patch.object(
        wrike_client,
        "ACCESS_TOKEN",
        "test_access_token"
    ), patch.object(
        wrike_client,
        "API_HOST",
        "www.wrike.com"
    ):

        with pytest.raises(
            RuntimeError,
            match="Wrike connection failed"
        ):

            wrike_client.fetch_tasks("TEST-FOLDER")


@patch("wrike_client.requests.Session")
def test_fetch_tasks_handles_connection_error(mock_session):

    mock_session.return_value.__enter__.return_value.get.side_effect = (
        requests.ConnectionError("Connection unavailable")
    )

    with patch.object(
        wrike_client,
        "ACCESS_TOKEN",
        "test_access_token"
    ), patch.object(
        wrike_client,
        "API_HOST",
        "www.wrike.com"
    ):

        with pytest.raises(
            RuntimeError,
            match="Wrike connection failed"
        ):

            wrike_client.fetch_tasks("TEST-FOLDER")


# --------------------------------------------------
# 6. Test unexpected API response
# --------------------------------------------------

@patch("wrike_client.requests.Session")
def test_fetch_tasks_handles_invalid_response(mock_session):

    mock_response = Mock()

    mock_response.status_code = 200

    mock_response.json.return_value = {
        "unexpected": "response"
    }

    mock_session.return_value.__enter__.return_value.get.return_value = (
        mock_response
    )

    with patch.object(
        wrike_client,
        "ACCESS_TOKEN",
        "test_access_token"
    ), patch.object(
        wrike_client,
        "API_HOST",
        "www.wrike.com"
    ):

        with pytest.raises(
            RuntimeError,
            match="Invalid task data"
        ):

            wrike_client.fetch_tasks("TEST-FOLDER")


# --------------------------------------------------
# 7. Test task summary
# --------------------------------------------------

def test_print_task_summary(capsys):

    tasks = [
        {
            "id": "TASK-001",
            "title": "Procurement Request 001",
            "status": "Active"
        }
    ]

    wrike_client.print_task_summary(tasks)

    captured = capsys.readouterr()

    assert "Total tasks retrieved: 1" in captured.out
    assert "TASK-001" in captured.out
    assert "Procurement Request 001" in captured.out


def test_print_task_summary_empty(capsys):

    wrike_client.print_task_summary([])

    captured = capsys.readouterr()

    assert "Total tasks retrieved: 0" in captured.out
    assert "No procurement tasks found." in captured.out
