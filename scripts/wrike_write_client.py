
import json
import os
from pathlib import Path

import requests
from dotenv import dotenv_values, load_dotenv

from scripts.wrike_refresh_write_token import refresh_write_token


# --------------------------------------------------
# 1. Configuration
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT / ".env"

load_dotenv(ENV_FILE)

API_HOST = os.getenv("WRIKE_API_HOST")

# These fields belong to the human investigation process.
PROTECTED_FIELD_IDS = {
    "IEAG44OAJUAN4JCM",  # Resolution Verified
    "IEAG44OAJUAN4JCP",  # Resolution Notes
}


# --------------------------------------------------
# 2. Configuration validation
# --------------------------------------------------

def get_access_token():

    config = dotenv_values(ENV_FILE)
    access_token = config.get("WRIKE_WRITE_ACCESS_TOKEN")

    if not access_token:
        raise ValueError(
            "Missing Wrike configuration: "
            "WRIKE_WRITE_ACCESS_TOKEN"
        )

    return access_token


def validate_configuration():

    missing = []

    config = dotenv_values(ENV_FILE)

    if not config.get("WRIKE_WRITE_ACCESS_TOKEN"):
        missing.append("WRIKE_WRITE_ACCESS_TOKEN")

    if not API_HOST:
        missing.append("WRIKE_API_HOST")

    if missing:
        raise ValueError(
            "Missing Wrike configuration: "
            + ", ".join(missing)
        )


# --------------------------------------------------
# 3. Custom field validation
# --------------------------------------------------

def validate_custom_fields(custom_fields):

    if not isinstance(custom_fields, list):
        raise ValueError("Custom fields must be a list.")

    for field in custom_fields:

        if not isinstance(field, dict):
            raise ValueError(
                "Each custom field must be a dictionary."
            )

        if not field.get("id"):
            raise ValueError(
                "Every custom field requires an ID."
            )

        if "value" not in field:
            raise ValueError(
                f"Custom field {field['id']} requires a value."
            )


# --------------------------------------------------
# 4. API request helpers
# --------------------------------------------------

def get_headers():

    return {
        "Authorization": f"Bearer {get_access_token()}",
        "Accept": "application/json",
    }


def handle_response(response):

    print("Wrike API HTTP status:", response.status_code)

    response.raise_for_status()

    try:
        result = response.json()
    except ValueError:
        raise RuntimeError(
            "Wrike returned invalid JSON."
        ) from None

    if not isinstance(result, dict):
        raise RuntimeError(
            "Unexpected Wrike response format."
        )

    data = result.get("data")

    if not isinstance(data, list) or not data:
        raise RuntimeError(
            "Wrike did not return the expected task."
        )

    return data[0]


def send_write_request(request_func, url, payload, operation):

    validate_configuration()

    try:

        response = request_func(
            url,
            headers=get_headers(),
            params=payload,
            timeout=30,
        )

        # Refresh only when Wrike explicitly rejects authentication.
        if response.status_code == 401:

            print(
                "Wrike returned HTTP 401. "
                "Refreshing write credentials."
            )

            try:
                refresh_write_token()

            except (ValueError, RuntimeError, requests.RequestException):
                raise RuntimeError(
                    "Wrike write-token refresh failed. "
                    "The original request was not retried."
                ) from None

            # get_headers() reads the replacement token from .env.
            # Retry exactly once.
            response = request_func(
                url,
                headers=get_headers(),
                params=payload,
                timeout=30,
            )

        return handle_response(response)

    except requests.RequestException as error:

        raise RuntimeError(
            f"Wrike task {operation} failed: {error}"
        ) from error


# --------------------------------------------------
# 5. Create exception task
# --------------------------------------------------

def create_exception_task(
    folder_id,
    title,
    description,
    custom_fields,
    importance="Normal",
    dry_run=True,
):

    if not folder_id:
        raise ValueError(
            "Exception folder ID is required."
        )

    if not title or not title.strip():
        raise ValueError(
            "Task title is required."
        )

    validate_custom_fields(custom_fields)

    if importance not in {"High", "Normal", "Low"}:
        raise ValueError(
            "Invalid task importance."
        )

    payload = {
        "title": title,
        "description": description,
        "status": "Active",
        "importance": importance,
        "descriptionFormat": "Markdown",
        "customFields": json.dumps(custom_fields),
    }

    if dry_run:

        print("\nDRY RUN: CREATE EXCEPTION TASK")
        print("==============================")
        print("Folder ID:", folder_id)
        print("Title:", title)
        print("Importance:", importance)
        print("Custom fields:", len(custom_fields))
        print("No changes made to Wrike.")

        return {
            "dry_run": True,
            "operation": "create",
            "title": title,
            "folder_id": folder_id,
        }

    url = (
        f"https://{API_HOST}/api/v4/"
        f"folders/{folder_id}/tasks"
    )

    task = send_write_request(
        requests.post,
        url,
        payload,
        "creation",
    )

    return {
        "dry_run": False,
        "operation": "create",
        "task": task,
    }


# --------------------------------------------------
# 6. Update existing exception task
# --------------------------------------------------

def update_exception_task(
    task_id,
    custom_fields,
    dry_run=True,
):

    if not task_id:
        raise ValueError(
            "Wrike task ID is required."
        )

    validate_custom_fields(custom_fields)

    attempted_protected_fields = [
        field["id"]
        for field in custom_fields
        if field["id"] in PROTECTED_FIELD_IDS
    ]

    if attempted_protected_fields:
        raise ValueError(
            "Update blocked. Resolution fields are protected: "
            + ", ".join(attempted_protected_fields)
        )

    payload = {
        "customFields": json.dumps(custom_fields),
    }

    if dry_run:

        print("\nDRY RUN: UPDATE EXCEPTION TASK")
        print("==============================")
        print("Task ID:", task_id)
        print("Custom fields to update:", len(custom_fields))
        print("Protected fields: unchanged")
        print("No changes made to Wrike.")

        return {
            "dry_run": True,
            "operation": "update",
            "task_id": task_id,
        }

    url = (
        f"https://{API_HOST}/api/v4/"
        f"tasks/{task_id}"
    )

    task = send_write_request(
        requests.put,
        url,
        payload,
        "update",
    )

    return {
        "dry_run": False,
        "operation": "update",
        "task": task,
    }
