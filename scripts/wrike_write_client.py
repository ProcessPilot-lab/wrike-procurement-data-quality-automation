
import json
import os
from pathlib import Path

import requests
from dotenv import load_dotenv


# --------------------------------------------------
# 1. Configuration
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent

load_dotenv(ROOT / ".env")

ACCESS_TOKEN = os.getenv("WRIKE_WRITE_ACCESS_TOKEN")
API_HOST = os.getenv("WRIKE_API_HOST")

# These fields belong to the human investigation process.
PROTECTED_FIELD_IDS = {
    "IEAG44OAJUAN4JCM",  # Resolution Verified
    "IEAG44OAJUAN4JCP",  # Resolution Notes
}


# --------------------------------------------------
# 2. Configuration validation
# --------------------------------------------------

def validate_configuration():

    missing = []

    if not ACCESS_TOKEN:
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

    validate_configuration()

    return {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Accept": "application/json",
    }


def handle_response(response):

    print("Wrike API HTTP status:", response.status_code)

    response.raise_for_status()

    result = response.json()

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

    validate_configuration()

    url = (
        f"https://{API_HOST}/api/v4/"
        f"folders/{folder_id}/tasks"
    )

    try:

        response = requests.post(
            url,
            headers=get_headers(),
            params=payload,
            timeout=30,
        )

        task = handle_response(response)

        return {
            "dry_run": False,
            "operation": "create",
            "task": task,
        }

    except requests.RequestException as error:

        raise RuntimeError(
            f"Wrike task creation failed: {error}"
        ) from error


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

    validate_configuration()

    url = (
        f"https://{API_HOST}/api/v4/"
        f"tasks/{task_id}"
    )

    try:

        response = requests.put(
            url,
            headers=get_headers(),
            params=payload,
            timeout=30,
        )

        task = handle_response(response)

        return {
            "dry_run": False,
            "operation": "update",
            "task": task,
        }

    except requests.RequestException as error:

        raise RuntimeError(
            f"Wrike task update failed: {error}"
        ) from error
