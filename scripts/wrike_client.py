
import os
from pathlib import Path

import requests
from dotenv import load_dotenv


# --------------------------------------------------
# 1. Load configuration
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent

load_dotenv(ROOT / ".env")

ACCESS_TOKEN = os.getenv("WRIKE_ACCESS_TOKEN")
API_HOST = os.getenv("WRIKE_API_HOST")


# --------------------------------------------------
# 2. Validate configuration
# --------------------------------------------------

def validate_configuration():

    missing = []

    if not ACCESS_TOKEN:
        missing.append("WRIKE_ACCESS_TOKEN")

    if not API_HOST:
        missing.append("WRIKE_API_HOST")

    if missing:
        raise ValueError(
            "Missing Wrike configuration: "
            + ", ".join(missing)
        )


# --------------------------------------------------
# 3. Retrieve tasks from Wrike
# --------------------------------------------------

def fetch_tasks(folder_id):

    validate_configuration()

    if not folder_id:
        raise ValueError("Wrike folder ID is required.")

    url = (
        f"https://{API_HOST}/api/v4/"
        f"folders/{folder_id}/tasks"
    )

    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Accept": "application/json"
    }

    params = {
        "fields": '["description", "customFields"]',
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

                print(
                    "Wrike API HTTP status:",
                    response.status_code
                )

                response.raise_for_status()

                result = response.json()

                if not isinstance(result, dict):
                    raise RuntimeError(
                        "Unexpected Wrike response format."
                    )

                tasks = result.get("data")

                if not isinstance(tasks, list):
                    raise RuntimeError(
                        "Invalid task data returned by Wrike."
                    )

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
# 4. Display retrieval summary
# --------------------------------------------------

def print_task_summary(tasks):

    print("\nWRIKE TASK RETRIEVAL")
    print("===================")

    print("Total tasks retrieved:", len(tasks))

    if not tasks:
        print("No procurement tasks found.")
        return

    for number, task in enumerate(tasks, start=1):

        print(f"\nTASK {number}")
        print("------------------------")

        print("Title:", task.get("title", "Not available"))
        print("Task ID:", task.get("id", "Not available"))
        print("Status:", task.get("status", "Not available"))
